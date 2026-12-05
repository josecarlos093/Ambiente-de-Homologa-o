import io
import unicodedata
import secured_fields
from cryptography.fernet import Fernet

from django.db import models
from django.utils import timezone
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.validators import MinValueValidator

from configuracao.models import Categoria, Caixa

def normalizar_texto_busca(texto):
    if not texto:
        return ''

    texto = unicodedata.normalize('NFKD', texto)

    texto = ''.join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    return texto.casefold().strip()

class MeioPagamento(models.TextChoices):
    DINHEIRO = 'dinheiro', 'Dinheiro'
    PIX = 'pix', 'Pix'
    CARTAO_CREDITO = 'cartao_credito', 'Cartão de Crédito'
    CARTAO_DEBITO = 'cartao_debito', 'Cartão de Débito'
    TRANSFERENCIA = 'transferencia', 'Transferência'
    BOLETO = 'boleto', 'Boleto'

def caminho_comprovante_despesa(instance, filename):
    return f'financeiro/comprovantes/despesas/{filename}'

def caminho_comprovante_receita_sem_vinculo(instance, filename):
    return f'financeiro/comprovantes/receitas_sem_vinculo/{filename}'

class TipoRepeticao(models.TextChoices):
    SEMANAL = 'semanal', 'Semanalmente'
    QUINZENAL = 'quinzenal', 'Quinzenalmente'
    MENSAL = 'mensal', 'Mensalmente'
    ANUAL = 'anual', 'Anualmente'


class ArquivoCriptografadoMixin:

    def criptografar_comprovante(self, campo):
        arquivo = getattr(self, campo)

        if not arquivo:
            return

        if getattr(arquivo, '_committed', False):
            return

        fernet = Fernet(settings.FOTO_ENCRYPTION_KEY.encode())

        arquivo.seek(0)
        conteudo = arquivo.read()

        if not conteudo:
            raise ValueError('O comprovante está vazio.')

        conteudo_criptografado = fernet.encrypt(conteudo)

        nome_original = arquivo.name

        setattr(
            self,
            campo,
            ContentFile(
                conteudo_criptografado,
                name=f'{nome_original}.enc'
            )
        )

    def obter_comprovante(self, campo):
        arquivo = getattr(self, campo)

        if not arquivo:
            return None

        fernet = Fernet(settings.FOTO_ENCRYPTION_KEY.encode())

        with arquivo.open('rb') as arquivo_aberto:
            conteudo_criptografado = arquivo_aberto.read()

        conteudo = fernet.decrypt(conteudo_criptografado)

        return io.BytesIO(conteudo)


class Despesa(ArquivoCriptografadoMixin, models.Model):
    descricao = secured_fields.EncryptedCharField(max_length=200)
    valor = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    data_vencimento = models.DateField()
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='despesas')
    caixa = models.ForeignKey(Caixa, on_delete=models.PROTECT, related_name='despesas')
    meio_pagamento = models.CharField(max_length=20, choices=MeioPagamento.choices, blank=True)
    observacao = secured_fields.EncryptedTextField(max_length=500, blank=True)
    comprovante = models.FileField(upload_to=caminho_comprovante_despesa, blank=True, null=True)

    despesa_repete = models.BooleanField(default=False)
    tipo_repeticao = models.CharField(max_length=10, choices=TipoRepeticao.choices, blank=True, null=True, default=None)
    recorrencia = models.PositiveSmallIntegerField(blank=True, null=True, validators=[MinValueValidator(1)])
    pago = models.BooleanField(default=False)
    data_pagamento = models.DateField(blank=True, null=True)
    descricao_busca = models.CharField(max_length=200, blank=True,
        default='',
        db_index=True,
        editable=False
    )

    def save(self, *args, **kwargs):

        self.descricao_busca = normalizar_texto_busca(
            str(self.descricao or '')
        )

        self.criptografar_comprovante('comprovante')

        if self.pago and not self.data_pagamento:
            self.data_pagamento = timezone.localdate()

        elif not self.pago:
            self.data_pagamento = None

        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields'])
            kwargs['update_fields'].update({
                'descricao_busca',
                'data_pagamento',
            })

        super().save(*args, **kwargs)

    def __str__(self):
        return self.descricao

class ReceitaSemVinculo(ArquivoCriptografadoMixin, models.Model):
    descricao = secured_fields.EncryptedCharField(max_length=200)
    valor = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    pago = models.BooleanField(default=False)
    data_vencimento = models.DateField()
    data_pagamento = models.DateField(blank=True, null=True)
    observacao = secured_fields.EncryptedTextField(max_length=500, blank=True)
    comprovante = models.FileField(upload_to=caminho_comprovante_receita_sem_vinculo, blank=True, null=True)
    descricao_busca = models.CharField(
        max_length=200,
        blank=True,
        default='',
        db_index=True,
        editable=False
    )

    def save(self, *args, **kwargs):

        self.descricao_busca = normalizar_texto_busca(
            str(self.descricao or '')
        )

        self.criptografar_comprovante('comprovante')

        if self.pago and not self.data_pagamento:
            self.data_pagamento = timezone.localdate()

        elif not self.pago:
            self.data_pagamento = None

        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields'])
            kwargs['update_fields'].update({
                'descricao_busca',
                'data_pagamento',
            })

        super().save(*args, **kwargs)

    def __str__(self):
        return self.descricao