import io
from cryptography.fernet import Fernet
from django.conf import settings
from django.core.files.base import ContentFile
import uuid
import secured_fields
from django.db import models, transaction
from datetime import date, datetime
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from usuarios.models import UF, Sexo, DentistaPerfil, User
from configuracao.models import ComoChegouPaciente, Etiqueta, Plano, Tratamento, Anamnese, PerguntaAnamnese

class Pais(models.Model):
    nome = models.CharField(max_length=100) 
    sigla = models.CharField(max_length=2) 
    ddi = models.CharField(max_length=5)    

    def __str__(self):
        return self.nome

class Paciente(models.Model):
    STATUS = [('ativo', 'Ativo'), ('inativo', 'Inativo')]
    TIPO_DOCUMENTO = [('b', 'Brasileiro'), ('e', 'Estrangeiro')]

    foto = models.ImageField(upload_to='pacientes/', blank=True, null=True)
    nome = secured_fields.EncryptedCharField(max_length=200)
    tipo_documento = models.CharField(max_length=1, choices=TIPO_DOCUMENTO, default='b')
    sexo = secured_fields.EncryptedCharField(max_length=1, choices=Sexo)
    data_nascimento = secured_fields.EncryptedCharField()
    ativo = models.CharField(max_length=10, choices=STATUS, default='ativo')
    numero_prontuario = models.CharField(max_length=30, unique=True, blank=True, null=True)
    celular = secured_fields.EncryptedCharField(max_length=15, blank=True, null=True)
    codigo_pais_celular = models.ForeignKey(Pais, on_delete=models.PROTECT, blank=True, null=True, related_name='paciente_celular_pais')
    como_chegou_paciente = models.ForeignKey(ComoChegouPaciente, on_delete=models.PROTECT, blank=True, null=True)
    etiquetas = models.ManyToManyField(Etiqueta, blank=True, related_name='pacientes')
    plano_paciente = models.ForeignKey(Plano, on_delete=models.PROTECT, blank=True, null=True)
    email = secured_fields.EncryptedCharField(max_length=254, blank=True, null=True)

    def __str__(self):
        return self.nome

    @property
    def documento(self):
        if self.tipo_documento == 'b':
            return getattr(self, 'documento_brasil', None)

        if self.tipo_documento == 'e':
            return getattr(self, 'documento_estrangeiro', None)

        return None

    @property
    def idade(self):
        if not self.data_nascimento:
            return ""

        nascimento = self.data_nascimento

        if isinstance(nascimento, str):
            try:
                nascimento = date.fromisoformat(nascimento)
            except ValueError:
                return ""

        elif isinstance(nascimento, datetime):
            nascimento = nascimento.date()

        hoje = date.today()

        return (
            hoje.year - nascimento.year -
            ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
        )

class ResponsavelPaciente(models.Model):
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='responsaveis')
    nome = secured_fields.EncryptedCharField(max_length=200)
    data_nascimento = secured_fields.EncryptedCharField(blank=True, null=True)
    celular = secured_fields.EncryptedCharField(max_length=15, blank=True, null=True)
    codigo_pais_celular = models.ForeignKey(Pais, on_delete=models.PROTECT, blank=True, null=True, related_name='responsavel_celular_pais')
    email = secured_fields.EncryptedCharField(max_length=254, blank=True, null=True)
    obsevacao = secured_fields.EncryptedTextField(blank=True, null=True)

    def __str__(self):
        return self.nome

class DocumentoBrasil(models.Model):
    paciente = models.OneToOneField(Paciente, on_delete=models.CASCADE, related_name='documento_brasil')
    cpf = secured_fields.EncryptedCharField(max_length=14)
    rg = secured_fields.EncryptedCharField(max_length=20, blank=True, null=True)
    cpf_responsavel = secured_fields.EncryptedCharField(max_length=14, blank=True, null=True)

    cep = secured_fields.EncryptedCharField(max_length=9, blank=True, null=True)
    rua = secured_fields.EncryptedCharField(max_length=120, blank=True, null=True)
    numero = secured_fields.EncryptedCharField(max_length=5 , blank=True, null=True)
    complemento = secured_fields.EncryptedCharField(max_length=255, blank=True, null=True)
    bairro = secured_fields.EncryptedCharField(max_length=128, blank=True, null=True)
    cidade = secured_fields.EncryptedCharField(max_length=50, blank=True, null=True)
    estado = secured_fields.EncryptedCharField(max_length=2, choices=UF.choices, blank=True, null=True)

    def __str__(self):
        return f"{self.paciente.nome}"

class DocumentoEstrangeiro(models.Model):
    paciente = models.OneToOneField(Paciente, on_delete=models.CASCADE, related_name='documento_estrangeiro')
    documento = secured_fields.EncryptedCharField(max_length=50)
    documento_responsavel = secured_fields.EncryptedCharField(max_length=50, blank=True, null=True)
    pais_origem = models.ForeignKey(Pais, on_delete=models.PROTECT, related_name='pacientes_estrangeiros')
    rua = secured_fields.EncryptedCharField(max_length=150, blank=True, null=True)
    numero = secured_fields.EncryptedCharField(max_length=10, blank=True, null=True)
    complemento = secured_fields.EncryptedCharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.paciente.nome}"

class FotoTratamento(models.Model):
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='fotos_tratamentos')
    foto = models.FileField(upload_to='tratamentos/')
    titulo = secured_fields.EncryptedCharField(max_length=100)
    descricao = secured_fields.EncryptedCharField(max_length=300, blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.foto and not self.foto._committed:
            fernet = Fernet(
                settings.FOTO_ENCRYPTION_KEY.encode()
            )

            self.foto.seek(0)
            conteudo = self.foto.read()

            if not conteudo:
                raise ValueError('A imagem está vazia.')

            conteudo_criptografado = fernet.encrypt(conteudo)

            nome = self.foto.name

            self.foto = ContentFile(
                conteudo_criptografado,
                name=f'{nome}.enc'
            )

        super().save(*args, **kwargs)

    def obter_imagem(self):
        if not self.foto:
            return None

        fernet = Fernet(settings.FOTO_ENCRYPTION_KEY.encode())
        conteudo_criptografado = self.foto.read()
        conteudo = fernet.decrypt(conteudo_criptografado)

        return io.BytesIO(conteudo)

    def __str__(self):
        return f'{self.paciente.nome} - {self.titulo}'

class PreenchimentoAnamnese(models.Model):
    class Origem(models.TextChoices):
        PROFISSIONAL = 'PRO', 'Profissional'
        PACIENTE = 'PAC', 'Paciente'

    class Status(models.TextChoices):
        PENDENTE = 'PEN', 'Pendente'
        EM_ANDAMENTO = 'AND', 'Em andamento'
        CONCLUIDO = 'CON', 'Concluído'

    anamnese = models.ForeignKey(Anamnese, on_delete=models.PROTECT, related_name='preenchimentos')
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='anamneses')
    profissional = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,  blank=True)
    origem = models.CharField(max_length=3, choices=Origem.choices)
    codigo_acesso = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=3, choices=Status.choices, default=Status.PENDENTE)
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_conclusao = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.anamnese} - {self.paciente}'

class RespostaAnamnese(models.Model):
    class OpcaoResposta(models.TextChoices):
        SIM = 'S', 'Sim'
        NAO = 'N', 'Não'
        NAO_SEI = 'NS', 'Não Sei'
        ESQUERDA = 'E', 'Esquerda'
        DIREITA = 'D', 'Direita'

    preenchimento = models.ForeignKey(
        PreenchimentoAnamnese,
        on_delete=models.CASCADE,
        related_name='respostas'
    )
    pergunta = models.ForeignKey(PerguntaAnamnese, on_delete=models.PROTECT, related_name='respostas')
    resposta = secured_fields.EncryptedCharField(max_length=255, blank=True, null=True)
    opcao_resposta = secured_fields.EncryptedCharField(max_length=2, choices=OpcaoResposta.choices, blank=True, null=True)
    texto_complementar = secured_fields.EncryptedTextField(blank=True, null=True)
    data_resposta = models.DateTimeField(auto_now=True)

    @property
    def gerar_alerta(self):
        pergunta = self.pergunta

        if not pergunta.alerta:
            return False

        return (self.opcao_resposta == pergunta.resposta_alerta)

    @property
    def mensagem_alerta(self):
        if self.gerar_alerta:
            return self.pergunta.mensagem_alerta

        return None
    
class Orcamento(models.Model):
    class TipoDesconto(models.TextChoices):
        PORCENTAGEM = 'P', 'Porcentagem'
        VALOR_FIXO = 'V', 'Valor fixo'

    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='orcamentos')
    descricao = secured_fields.EncryptedTextField(max_length=200)
    responsavel_orcamento = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orcamentos_responsavel')
    data = models.DateTimeField()
    plano = models.ForeignKey(Plano, on_delete=models.PROTECT, blank=True, null=True)
    dentista = models.ForeignKey(DentistaPerfil, on_delete=models.SET_NULL, null=True, blank=True, related_name='orcamentos_dentista')
    valor_entrada = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))])
    desconto_tipo = models.CharField(max_length=1, choices=TipoDesconto.choices, default=TipoDesconto.VALOR_FIXO)
    desconto = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('100.00'))])

    @property
    def subtotal(self):
        return sum((item.valor for item in self.itens.all()), Decimal('0.00'))

    @property
    def valor_desconto(self):
        if self.desconto_tipo == self.TipoDesconto.PORCENTAGEM:
            return (self.subtotal * self.desconto / Decimal('100')).quantize(Decimal('0.01'))

        return min(self.desconto, self.subtotal)

    @property
    def valor_total(self):
        return self.subtotal - self.valor_desconto

    @property
    def saldo_restante(self):
        return max(Decimal('0.00'), self.valor_total - self.valor_entrada)

class ItemOrcamento(models.Model):
    class DenteRegiao(models.TextChoices):
        DENTE_18 = '18', '18'; DENTE_17 = '17', '17'; DENTE_16 = '16', '16'; DENTE_15 = '15', '15'; DENTE_14 = '14', '14'; DENTE_13 = '13', '13'; DENTE_12 = '12', '12'; DENTE_11 = '11', '11';
        DENTE_21 = '21', '21'; DENTE_22 = '22', '22'; DENTE_23 = '23', '23'; DENTE_24 = '24', '24'; DENTE_25 = '25', '25'; DENTE_26 = '26', '26'; DENTE_27 = '27', '27'; DENTE_28 = '28', '28';
        DENTE_48 = '48', '48'; DENTE_47 = '47', '47'; DENTE_46 = '46', '46'; DENTE_45 = '45', '45'; DENTE_44 = '44', '44'; DENTE_43 = '43', '43'; DENTE_42 = '42', '42'; DENTE_41 = '41', '41';
        DENTE_31 = '31', '31'; DENTE_32 = '32', '32'; DENTE_33 = '33', '33'; DENTE_34 = '34', '34'; DENTE_35 = '35', '35'; DENTE_36 = '36', '36'; DENTE_37 = '37', '37'; DENTE_38 = '38', '38';

        DENTE_55 = '55', '55'; DENTE_54 = '54', '54'; DENTE_53 = '53', '53'; DENTE_52 = '52', '52'; DENTE_51 = '51', '51';
        DENTE_61 = '61', '61'; DENTE_62 = '62', '62'; DENTE_63 = '63', '63'; DENTE_64 = '64', '64'; DENTE_65 = '65', '65';
        DENTE_85 = '85', '85'; DENTE_84 = '84', '84'; DENTE_83 = '83', '83'; DENTE_82 = '82', '82'; DENTE_81 = '81', '81';
        DENTE_71 = '71', '71'; DENTE_72 = '72', '72'; DENTE_73 = '73', '73'; DENTE_74 = '74', '74'; DENTE_75 = '75', '75';
    
        MAXILA = 'MA', 'Maxila'
        MANDIBULA = 'MD', 'Mandibula'
        FACE = 'FA', 'Face'
        ARCADA_SUPERIOR = 'AS', 'Arcada Superior'
        ARCADA_INFERIOR = 'AI', 'Arcada Inferior'
        ARCADA = 'AR', 'Arcadas'

    orcamento = models.ForeignKey(Orcamento, on_delete=models.CASCADE, related_name='itens')
    dente_regiao = models.CharField(max_length=2, choices=DenteRegiao.choices)
    tratamento = models.ForeignKey(Tratamento, on_delete=models.PROTECT)
    valor = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])

    def __str__(self):
        return (
            f'{self.get_dente_regiao_display()} - '
            f'{self.tratamento} - R$ {self.valor}'
        )

class Debito(models.Model):
    class Status(models.TextChoices):
        PENDENTE = 'PENDENTE', 'Pendente'
        PAGO = 'PAGO', 'Pago'

    class TipoPagamento(models.TextChoices):
        MANUAL = 'MANUAL', 'Recebimento manual'
        PIX = 'PIX', 'PIX'
        CARTAO_CREDITO = 'CARTAO_CREDITO', 'Cartão de crédito'

    orcamento = models.OneToOneField(Orcamento, on_delete=models.PROTECT, related_name='debito')
    paciente = models.ForeignKey(Paciente, on_delete=models.PROTECT, related_name='debitos')
    valor_total = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDENTE)
    tipo_pagamento = models.CharField(max_length=20, choices=TipoPagamento.choices, blank=True, null=True)
    data_vencimento = models.DateField(blank=True, null=True)
    data_pagamento = models.DateTimeField(blank=True, null=True)
    observacao = secured_fields.EncryptedTextField(blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Débito #{self.id} - {self.paciente}'

    @property
    def saldo_devedor(self):
        if self.status == self.Status.PAGO:
            return Decimal('0.00')

        return self.valor_total

    @classmethod
    @transaction.atomic
    def gerar_debito(cls, orcamento):
        valor_devedor = orcamento.saldo_restante

        if valor_devedor <= Decimal('0.00'):
            return None

        debito, criado = cls.objects.get_or_create(orcamento=orcamento, defaults={'paciente': orcamento.paciente, 'valor_total': valor_devedor})

        return debito

    @transaction.atomic
    def quitar(self, tipo_pagamento):
        debito = Debito.objects.select_for_update().get(pk=self.pk)

        if debito.status == self.Status.PAGO:
            raise ValidationError('Este débito já está pago.')

        if tipo_pagamento not in dict(self.TipoPagamento.choices):
            raise ValidationError('Tipo de pagamento inválido.')

        Recebimento.objects.create(debito=debito, valor=debito.valor_total, tipo_pagamento=tipo_pagamento)

        debito.status = self.Status.PAGO
        debito.tipo_pagamento = tipo_pagamento
        debito.data_pagamento = timezone.now()
        debito.save(update_fields=['status', 'tipo_pagamento', 'data_pagamento'])

        self.refresh_from_db()

        return self

class Recebimento(models.Model):
    class TipoPagamento(models.TextChoices):
        MANUAL = 'MANUAL', 'Recebimento manual'
        PIX = 'PIX', 'PIX'
        CARTAO_CREDITO = 'CARTAO_CREDITO', 'Cartão de crédito'

    debito = models.ForeignKey(Debito, on_delete=models.PROTECT, related_name='recebimentos')
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    tipo_pagamento = models.CharField(max_length=20, choices=TipoPagamento.choices)
    data_recebimento = models.DateTimeField(auto_now_add=True)
    observacao = secured_fields.EncryptedTextField(blank=True, null=True)

    def __str__(self):
        return f'Recebimento - R$ {self.valor}'