from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError

class Sexo(models.TextChoices):
    MASCULINO = 'M', 'Masculino'
    FEMININO = 'F', 'Feminino'

class UF(models.TextChoices):
    AC = 'AC', 'Acre'; AL = 'AL', 'Alagoas'; AP = 'AP', 'Amapá'; AM = 'AM', 'Amazonas'; BA = 'BA', 'Bahia'; CE = 'CE', 'Ceará'; DF = 'DF', 'Distrito Federal'; ES = 'ES', 'Espírito Santo'; GO = 'GO', 'Goiás'; MA = 'MA', 'Maranhão'; MT = 'MT', 'Mato Grosso'; MS = 'MS', 'Mato Grosso do Sul'; MG = 'MG', 'Minas Gerais'; PA = 'PA', 'Pará'; PB = 'PB', 'Paraíba'; PR = 'PR', 'Paraná'; PE = 'PE', 'Pernambuco'; PI = 'PI', 'Piauí'; RJ = 'RJ', 'Rio de Janeiro'; RN = 'RN', 'Rio Grande do Norte'; RS = 'RS', 'Rio Grande do Sul'; RO = 'RO', 'Rondônia'; RR = 'RR', 'Roraima'; SC = 'SC', 'Santa Catarina'; SP = 'SP', 'São Paulo'; SE = 'SE', 'Sergipe'; TO = 'TO', 'Tocantins'

def caminho_foto_usuario(instance, filename):
    user = instance.user

    if user.groups.filter(name='Administrador').exists():
        pasta = 'usuarios/administradores'
    elif user.groups.filter(name='Dentista').exists():
        pasta = 'usuarios/dentistas'
    elif user.groups.filter(name='Recepcionista').exists():
        pasta = 'usuarios/recepcionistas'
    else:
        raise ValidationError("Usuário não pertence a um grupo permitido para envio de foto.")

    return f'{pasta}/{user.id}_{filename}'

class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    foto = models.ImageField(upload_to=caminho_foto_usuario, blank=True, null=True)
    sexo = models.CharField(max_length=1, choices=Sexo.choices)
    data_nascimento = models.DateField(null=True, blank=True)
    cpf = models.CharField(max_length=11, unique=True, blank=True, null=True)
    telefone = models.CharField(max_length=15, blank=True, null=True)
    whatsapp = models.CharField(max_length=15, blank=True, null=True)
    cep = models.CharField(max_length=8, blank=True, null=True)
    rua = models.CharField(max_length=150, blank=True, null=True)
    numero = models.CharField(max_length=10, blank=True, null=True)
    complemento = models.CharField(max_length=100, blank=True, null=True)
    bairro = models.CharField(max_length=100, blank=True, null=True)
    cidade = models.CharField(max_length=100, blank=True, null=True)
    estado = models.CharField(max_length=2, choices=UF.choices, blank=True, null=True )

    def __str__(self):
        return self.user.get_full_name() or self.user.username

class DentistaPerfil(models.Model):
    class ConselhoChoices(models.TextChoices):
        CRM = 'CRM', 'CRM'
        CRO = 'CRO', 'CRO'

    perfil = models.OneToOneField(Perfil, on_delete=models.CASCADE)
    conselho_tipo = models.CharField(max_length=3, choices=ConselhoChoices.choices, blank=True,
    null=True)
    numero_conselho = models.CharField(max_length=50, blank=True, null=True)
    uf_conselho = models.CharField(max_length=2, choices=UF.choices, blank=True,
    null=True)

    def __str__(self):
        return self.perfil.user.get_full_name() or self.perfil.user.username

@receiver(post_save, sender=User)
def criar_perfil(sender, instance, created, **kwargs):
    if created:
        Perfil.objects.get_or_create(user=instance)

class HorarioAtendimento(models.Model):
    class DiasSemana(models.IntegerChoices):
        SEGUNDA = 0, 'Segunda-feira'
        TERCA = 1, 'Terça-feira'
        QUARTA = 2, 'Quarta-feira'
        QUINTA = 3, 'Quinta-feira'
        SEXTA = 4, 'Sexta-feira'
        SABADO = 5, 'Sábado'
        DOMINGO = 6, 'Domingo'

    dentista = models.ForeignKey(DentistaPerfil, on_delete=models.CASCADE, related_name='horarios_atendimento')
    dia_semana = models.IntegerField(choices=DiasSemana.choices)
    ativo = models.BooleanField(default=True, verbose_name='Atende neste dia?')
    horario_inicio = models.TimeField(null=True, blank=True)
    horario_fim = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ['dia_semana']
        constraints = [
            models.UniqueConstraint(
                fields=['dentista', 'dia_semana'],
                name='unique_dia_horario_dentista'
            )
        ]

    def clean(self):
        if not self.ativo:
            return

        if not self.horario_inicio or not self.horario_fim:
            raise ValidationError(
                'Informe o horário de início e fim.'
            )

        if self.horario_inicio >= self.horario_fim:
            raise ValidationError(
                'O início deve ser anterior ao fim.'
            )

    def __str__(self):
        return (
            f'{self.dentista} - '
            f'{self.get_dia_semana_display()}'
        )


class IntervaloAtendimento(models.Model):
    dentista = models.OneToOneField(DentistaPerfil, on_delete=models.CASCADE, related_name='intervalo_atendimento')
    horario_inicio = models.TimeField(verbose_name='Início do intervalo')
    horario_fim = models.TimeField(verbose_name='Fim do intervalo')

    def clean(self):
        if self.horario_inicio >= self.horario_fim:
            raise ValidationError(
                'O início do intervalo deve ser anterior ao fim.'
            )

    def __str__(self):
        return (
            f'{self.dentista} - '
            f'{self.horario_inicio} às {self.horario_fim}'
        )