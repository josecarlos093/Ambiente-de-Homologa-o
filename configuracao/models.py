from django.db import models, transaction
from tinymce.models import HTMLField
from django.template import Template, Context
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from usuarios.models import UF

# Dados Clinica
class DadosClinica(models.Model):
    nome = models.CharField(max_length=150, blank=True, null=True)
    nome_comunicacoes = models.CharField(max_length=30, blank=True, null=True)
    responsavel = models.CharField(max_length=150, blank=True, null=True)
    cnpj = models.CharField(max_length=18, blank=True, null=True)
    logo = models.ImageField(upload_to='logo_clinica/', blank=True, null=True)
    horario_inicio = models.TimeField(null=True, blank=True)
    horario_fim = models.TimeField(null=True, blank=True)
    email = models.EmailField(blank=True, null=True)
    telefone = models.CharField(max_length=15, blank=True, null=True)
    celular = models.CharField(max_length=15, blank=True, null=True)
    cep = models.CharField(max_length=9, blank=True, null=True)
    rua = models.CharField(max_length=120, blank=True, null=True)
    numero = models.CharField(max_length=5 , blank=True, null=True)
    complemento = models.CharField(max_length=255, blank=True)
    bairro = models.CharField(max_length=128, blank=True, null=True)
    cidade = models.CharField(max_length=50, blank=True, null=True)
    estado = models.CharField(max_length=2, choices=UF.choices, blank=True, null=True)

    def __str__(self):
        return self.nome

class Categoria(models.Model):
    nome = models.CharField(max_length=150, unique=True)

    def __str__(self):
        return self.nome

class Cadeira(models.Model):
    STATUS = [("a", "Ativo"), ("i", "Inativo")]

    nome = models.CharField(max_length=100, unique=True)
    padrao = models.BooleanField(default=False)
    status = models.CharField(max_length=1, choices=STATUS, default="a")

    def save(self, *args, **kwargs):
        if not Cadeira.objects.exists():
            self.padrao = True

        if self.padrao:
            Cadeira.objects.exclude(pk=self.pk).update(padrao=False)

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.padrao:
            raise ValidationError("Não é possível excluir a cadeira padrão.")
        super().delete(*args, **kwargs)

    def __str__(self):
        return self.nome

class Etiqueta(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    cor = models.CharField(max_length=20, default='#000000')

    def __str__(self):
        return self.nome

class ComoChegouPaciente(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome

class Caixa(models.Model):
    STATUS = [("a", "Ativo"), ("i", "Inativo")]

    nome = models.CharField(max_length=100, unique=True)
    padrao = models.BooleanField(default=False)
    status = models.CharField(max_length=1, choices=STATUS, default="a")

    def save(self, *args, **kwargs):
        if not Caixa.objects.exists():
            self.padrao = True

        if self.padrao:
            Caixa.objects.exclude(pk=self.pk).update(padrao=False)

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.padrao:
            raise ValidationError("Não é possível excluir a caixa padrão.")
        super().delete(*args, **kwargs)

    def __str__(self):
        return self.nome

class Especialidade(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome

class Tratamento(models.Model):
    especialidades = models.ManyToManyField(Especialidade, related_name="tratamentos")
    nome = models.CharField(max_length=150, unique=True)
    valor = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    custo = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    ativo = models.BooleanField(default=False)

    def __str__(self):
        return self.nome

class Plano(models.Model):
    nome = models.CharField(max_length=150, unique=True)
    tratamentos = models.ManyToManyField(Tratamento, through="PlanoTratamento", related_name="planos")
    padrao = models.BooleanField(default=False)

    class Meta:
        ordering = ["nome"]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.padrao:
                Plano.objects.exclude(pk=self.pk).update(padrao=False)

            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.padrao:
            raise ValidationError("Não é possível excluir o plano padrão.")

        super().delete(*args, **kwargs)

    def __str__(self):
        return self.nome

class PlanoTratamento(models.Model):
    plano = models.ForeignKey(Plano, on_delete=models.CASCADE, related_name="plano_tratamentos")
    tratamento = models.ForeignKey(Tratamento, on_delete=models.CASCADE, related_name="tratamento_planos")
    ativo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plano", "tratamento"],
                name="unique_plano_tratamento"
            )
        ]

    def __str__(self):

        return f"{self.plano} - {self.tratamento}"

class PerguntaAnamnese(models.Model):
    class TipoResposta(models.TextChoices):
        TEXTO = 'TX', 'Somente Texto'
        SIM_NAO_NAO_SEI = 'SNS', 'Sim/Não/Não Sei'
        SIM_NAO_NAO_SEI_TEXTO = 'SNST', 'Sim/Não/Não Sei + Texto'
        LADO = 'LD', 'Esquerda/Direita/Não Sei'

    class RespostaAlerta(models.TextChoices):
            SIM = 'S', 'É um alerta quando responder sim'
            NAO = 'N', 'É um alerta quando responder não'

    pergunta = models.CharField(max_length=255)
    tipo_resposta = models.CharField(max_length=4, choices=TipoResposta.choices)
    texto_auxiliar = models.CharField(max_length=150, blank=True, null=True)
    alerta = models.BooleanField(default=False)
    mensagem_alerta = models.CharField(max_length=255, blank=True, null=True)
    resposta_alerta = models.CharField(max_length=1, choices=RespostaAlerta.choices, blank=True, null=True)

    def __str__(self):
        return self.pergunta

class Anamnese(models.Model):
    nome = models.CharField(max_length=150, unique=True)
    perguntas = models.ManyToManyField(PerguntaAnamnese, blank=True, related_name="anamneses")

    def __str__(self):
        return self.nome



import re
import html

from django.db import models
from django.core.exceptions import ValidationError
from django.template import Template, Context
from django.utils import timezone

from configuracao.models import DadosClinica


class ModeloContrato(models.Model):

    nome = models.CharField(max_length=200, unique=True)

    padrao = models.BooleanField(default=False)

    texto = HTMLField()

    criado_em = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):

        if not ModeloContrato.objects.exists():
            self.padrao = True

        if self.padrao:
            ModeloContrato.objects.exclude(
                pk=self.pk
            ).update(padrao=False)

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):

        if self.padrao:
            raise ValidationError(
                "Não é possível excluir a caixa padrão."
            )

        super().delete(*args, **kwargs)

    def __str__(self):
        return self.nome


class Contrato(models.Model):

    modelo = models.ForeignKey(
        ModeloContrato,
        on_delete=models.PROTECT,
        related_name='contratos'
    )

    paciente = models.ForeignKey(
        'pacientes.Paciente',
        on_delete=models.PROTECT,
        related_name='contratos'
    )

    orcamento = models.OneToOneField(
        'pacientes.Orcamento',
        on_delete=models.PROTECT,
        related_name='contrato'
    )

    contrato_renderizado = models.TextField(
        blank=True,
        null=True
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Contrato - {self.paciente.nome}'

    # ==========================================
    # GERAR CONTRATO
    # ==========================================

    def gerar_contrato(self):

        paciente = self.paciente
        orcamento = self.orcamento

        # DOCUMENTO DO PACIENTE

        documento = paciente.documento

        cpf = ''
        cidade = ''
        endereco = ''
        bairro = ''
        cep = ''
        numero = ''
        complemento = ''

        if documento:

            if paciente.tipo_documento == 'b':

                cpf = getattr(documento, 'cpf', '') or ''
                cidade = getattr(documento, 'cidade', '') or ''
                endereco = getattr(documento, 'rua', '') or ''
                bairro = getattr(documento, 'bairro', '') or ''
                cep = getattr(documento, 'cep', '') or ''

            elif paciente.tipo_documento == 'e':

                cpf = getattr(documento, 'documento', '') or ''
                endereco = getattr(documento, 'rua', '') or ''

            numero = getattr(documento, 'numero', '') or ''
            complemento = getattr(documento, 'complemento', '') or ''

        endereco_completo = endereco

        if numero:
            endereco_completo += f', {numero}'

        if complemento:
            endereco_completo += f' - {complemento}'

        # DADOS DA CLÍNICA

        clinica = DadosClinica.objects.first()

        nome_clinica = (
            getattr(clinica, 'nome', '') or ''
            if clinica else ''
        )

        cnpj_clinica = (
            getattr(clinica, 'cnpj', '') or ''
            if clinica else ''
        )

        cidade_clinica = (
            getattr(clinica, 'cidade', '') or ''
            if clinica else ''
        )

        # TRATAMENTOS

        tratamentos = []

        for item in orcamento.itens.select_related('tratamento'):

            tratamentos.append(
                f'{item.tratamento} - '
                f'{item.get_dente_regiao_display()} - '
                f'R$ {item.valor:.2f}'
            )

        descricao = '\n'.join(tratamentos)

        # VALOR E DATA

        valor = f'{orcamento.valor_total:.2f}'

        hoje = timezone.localdate().strftime('%d/%m/%Y')

        # DADOS DISPONÍVEIS NO TEMPLATE

        dados = {

            'nome_paciente': paciente.nome,
            'nome_contratante': paciente.nome,

            'cpf_contratante': cpf,
            'cidade_contratante': cidade,
            'endereco_contratante': endereco_completo,
            'bairro_contratante': bairro,
            'cep_contratante': cep,

            'nome_contratada': nome_clinica,
            'cpf_cnpj_contratada': cnpj_clinica,
            'cidade_contratada': cidade_clinica,

            'hoje': hoje,

            'descricao_dos_tratamentos': descricao,
            'valor_contrato': valor,

            'paciente': paciente,
            'orcamento': orcamento,
            'clinica': clinica,
        }

        # RENDERIZAÇÃO DJANGO

        texto = Template(
            self.modelo.texto
        ).render(Context(dados))

        # SUBSTITUIÇÃO DOS TEXTOS DO EDITOR

        substituicoes = {

            'Nome Paciente': paciente.nome,
            'Nome Contratante': paciente.nome,

            'CPF Contratante': cpf,
            'Cidade Contratante': cidade,
            'Endereço Contratante': endereco_completo,
            'Bairro Contratante': bairro,
            'CEP Contratante': cep,

            'Nome Contratada': nome_clinica,
            'CNPJ/CPF Contratada': cnpj_clinica,
            'Cidade Contratada': cidade_clinica,

            'hoje': hoje,

            'Descrição dos Tratamentos': descricao,

            'Valor Contrato': f'R$ {valor}',
        }

        # REMOVE CARACTERES INVISÍVEIS

        texto = re.sub(
            r'[\ufeff\u200b\u200c\u200d]',
            '',
            texto
        )

        # SUBSTITUI OS CAMPOS

        for chave, valor_substituido in substituicoes.items():

            padrao = re.escape(chave)

            texto = re.sub(
                padrao,
                lambda match: html.escape(
                    str(valor_substituido)
                ),
                texto,
                flags=re.IGNORECASE
            )

        return texto

    # ==========================================
    # SALVAR CONTRATO
    # ==========================================

    def save(self, *args, **kwargs):

        self.contrato_renderizado = self.gerar_contrato()

        super().save(*args, **kwargs)
