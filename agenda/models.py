from datetime import datetime, timedelta
from django.db import models
from django.core.exceptions import ValidationError
from configuracao.models import DadosClinica, Plano, Etiqueta
from usuarios.models import DentistaPerfil, HorarioAtendimento, IntervaloAtendimento
from pacientes.models import Paciente

class Agendamento(models.Model):
    STATUS = [
        ('0', 'Agendado'),
        ('1', 'Cancelado pelo paciente'),
        ('2', 'Cancelada pelo profissional'),
        ('3', 'Falta'),
        ('4', 'Paciente aguardando'),
        ('5', 'Em atendimento'),
        ('6', 'Confirmada'),
        ('7', 'Finalizada'),
    ]

    paciente = models.ForeignKey(Paciente, on_delete=models.PROTECT, related_name='agendamentos')
    dentista = models.ForeignKey(DentistaPerfil, on_delete=models.PROTECT, related_name='agendamentos')
    data = models.DateField()
    horario_inicio = models.TimeField()
    horario_fim = models.TimeField(blank=True, null=True)
    duracao_minutos = models.PositiveIntegerField(default=20, verbose_name='Duração da consulta (minutos)')
    status = models.CharField(max_length=1, choices=STATUS, default='0')
    observacoes = models.TextField(blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def calcular_horario_fim(self):
        if not self.horario_inicio or not self.duracao_minutos:
            return None

        inicio = datetime.combine(self.data, self.horario_inicio)
        fim = inicio + timedelta(minutes=self.duracao_minutos)

        return fim.time()

    def clean(self):
        if not self.data or not self.horario_inicio:
            return

        if not self.duracao_minutos or self.duracao_minutos <= 0:
            raise ValidationError({'duracao_minutos': 'Informe uma duração válida.'})

        self.horario_fim = self.calcular_horario_fim()

        if self.data.weekday() > 6:
            raise ValidationError('Data inválida.')

        # Funcionamento da clínica
        clinica = DadosClinica.objects.first()

        if clinica:
            if (clinica.horario_inicio and self.horario_inicio < clinica.horario_inicio):
                raise ValidationError('Horário anterior à abertura da clínica.')

            if (clinica.horario_fim and self.horario_fim > clinica.horario_fim):
                raise ValidationError('Horário posterior ao fechamento da clínica.')

        # Expediente do dentista
        horario = HorarioAtendimento.objects.filter(dentista=self.dentista, dia_semana=self.data.weekday(), ativo=True).first()

        if not horario:
            raise ValidationError('O dentista não atende neste dia.')

        if (self.horario_inicio < horario.horario_inicio or self.horario_fim > horario.horario_fim):
            raise ValidationError('Horário fora da disponibilidade do dentista.')

        # Intervalo do dentista
        intervalo = IntervaloAtendimento.objects.filter(dentista=self.dentista).first()

        if intervalo:
            if (self.horario_inicio < intervalo.horario_fim and self.horario_fim > intervalo.horario_inicio):
                raise ValidationError('Este horário coincide com o intervalo do dentista.')

    def save(self, *args, **kwargs):
        self.full_clean()

        return super().save(*args, **kwargs)

    def __str__(self):
        return (
            f'{self.paciente} - {self.dentista} - '
            f'{self.data} {self.horario_inicio}'
        )

class Retorno(models.Model):
    class TipoRetorno(models.TextChoices):
        UM_MES = '1m', '1 mês'
        SEIS_MESES = '6m', '6 meses'
        DOZE_MESES = '12m', '12 meses'
        OUTRO = 'om', 'Outro mês'
        DATA = 'dt', 'Data específica'

    class Status(models.TextChoices):
        ABERTO = 'a', 'Aberto'
        CONCLUIDO = 'c', 'Concluído'

    agendamento = models.ForeignKey(Agendamento, on_delete=models.PROTECT, related_name='retornos', blank=True, null=True)
    paciente = models.ForeignKey(Paciente, on_delete=models.PROTECT, related_name='retornos')
    dentista = models.ForeignKey(DentistaPerfil, on_delete=models.PROTECT, related_name='retornos')
    status = models.CharField(max_length=1, choices=Status.choices, default=Status.ABERTO, verbose_name='Status')
    tipo_retorno = models.CharField(max_length=3, choices=TipoRetorno.choices, verbose_name='Retornar em',blank=True, null=True)
    meses = models.PositiveIntegerField(blank=True, null=True, verbose_name='Quantidade de meses')
    data_especifica = models.DateField(blank=True, null=True)
    data_prevista = models.DateField(blank=True, null=True)
    motivo_retorno = models.TextField(blank=True, null=True)
    concluido_em = models.DateTimeField(blank=True, null=True, verbose_name='Concluído em')
    criado_em = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.tipo_retorno == self.TipoRetorno.DATA:
            if not self.data_especifica:
                raise ValidationError({'data_especifica': 'Informe a data específica.'})

            self.data_prevista = self.data_especifica

        else:
            quantidade = {
                self.TipoRetorno.UM_MES: 1,
                self.TipoRetorno.SEIS_MESES: 6,
                self.TipoRetorno.DOZE_MESES: 12,
            }.get(self.tipo_retorno)

            if self.tipo_retorno == self.TipoRetorno.OUTRO:
                quantidade = self.meses

            if not quantidade or quantidade <= 0:
                raise ValidationError({
                    'meses': 'Informe uma quantidade válida de meses.'
                })

            self.meses = quantidade

            from dateutil.relativedelta import relativedelta

            if self.agendamento_id:
                data_base = self.agendamento.data
            else:
                from django.utils import timezone
                data_base = timezone.localdate()

            self.data_prevista = (
                data_base + relativedelta(months=quantidade)
            )

        if (
            self.agendamento_id
            and self.data_prevista <= self.agendamento.data
        ):
            raise ValidationError(
                'O retorno deve ser posterior à consulta.'
            )

    def save(self, *args, **kwargs):

        if self.agendamento_id:
            self.paciente = self.agendamento.paciente
            self.dentista = self.agendamento.dentista

        self.full_clean()

        return super().save(*args, **kwargs)

    def __str__(self):
        return f'Retorno de {self.paciente} - {self.data_prevista}'


class Encaixe(models.Model):
    class TurnoDesejado(models.TextChoices):
        MANHA = 'manha', 'Manhã'
        TARDE = 'tarde', 'Tarde'
        NOITE = 'noite', 'Noite'

    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='encaixes')
    dentista = models.ForeignKey(DentistaPerfil, on_delete=models.PROTECT, related_name='encaixes')
    qualquer_data = models.BooleanField(default=False)
    data_preferida = models.DateField(null=True, blank=True)
    turno_desejado = models.CharField(max_length=10, choices=TurnoDesejado.choices, blank=True)
    plano = models.ForeignKey(Plano, on_delete=models.CASCADE)
    urgente = models.BooleanField(default=False)
    etiqueta = models.ForeignKey(Etiqueta, on_delete=models.CASCADE, blank=True, null=True)
    observacao = models.TextField(max_length=500, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']

    def __str__(self):
        return f'Encaixe - {self.paciente}'
    
class Compromisso(models.Model):
    dentista = models.ForeignKey(DentistaPerfil, on_delete=models.PROTECT, related_name='compromissos')
    titulo = models.CharField(max_length=150)
    descricao = models.TextField()
    dia_inteiro = models.BooleanField(default=False)
    comeca_em = models.DateField()
    horario_inicio = models.TimeField(blank=True, null=True)
    termina_em = models.DateField(blank=True, null=True)
    horario_fim = models.TimeField(blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['comeca_em', 'horario_inicio']

    def clean(self):

        if not self.comeca_em or not self.termina_em:
            return

        if self.termina_em < self.comeca_em:
            raise ValidationError({
                'termina_em': 'A data final não pode ser anterior à inicial.'
            })

        if self.dia_inteiro:
            self.horario_inicio = None
            self.horario_fim = None
            return

        if not self.horario_inicio or not self.horario_fim:
            raise ValidationError(
                'Informe o horário de início e término.'
            )

        if (
            self.comeca_em == self.termina_em
            and self.horario_fim <= self.horario_inicio
        ):
            raise ValidationError({
                'horario_fim': 'O horário final deve ser posterior ao inicial.'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.titulo