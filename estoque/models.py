from django.db import models, transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

# Estoque
class ProdutoEstoque(models.Model):
    nome = models.CharField(max_length=150, unique=True)
    quantidade_atual = models.PositiveIntegerField(default=0)
    quantidade_ideal = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Produto do estoque'
        verbose_name_plural = 'Produtos do estoque'
        
    def __str__(self):
        return self.nome

class RetiradaEstoque(models.Model):
    produto = models.ForeignKey(ProdutoEstoque, on_delete=models.CASCADE, related_name='retiradas')
    quantidade_retirada = models.PositiveIntegerField()
    retirado_por = models.ForeignKey(User, on_delete=models.SET_NULL ,null=True,blank=True, related_name='retiradas_feitas')
    autorizado_por = models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True, related_name='retiradas_autorizadas')
    data_retirada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Retirada do estoque'
        verbose_name_plural = 'Retiradas do estoque'

    def clean(self):
        # Só valida a quantidade aqui.
        # A verificação do estoque é feita no save(),
        # dentro de uma transação com select_for_update().
        if self.quantidade_retirada <= 0:
            raise ValidationError(
                "A quantidade retirada deve ser maior que zero."
            )

    def save(self, *args, **kwargs):
        # Retirada já existente: apenas salva.
        if self.pk:
            return super().save(*args, **kwargs)

        with transaction.atomic():

            # Bloqueia o produto enquanto a retirada é processada.
            produto = (
                ProdutoEstoque.objects
                .select_for_update()
                .get(pk=self.produto_id)
            )

            # Verificação REAL do estoque.
            if self.quantidade_retirada > produto.quantidade_atual:
                raise ValidationError(
                    f"Estoque insuficiente. "
                    f"Disponível: {produto.quantidade_atual}."
                )

            # Dá baixa no estoque.
            produto.quantidade_atual -= self.quantidade_retirada
            produto.save(update_fields=["quantidade_atual"])

            # Registra a retirada.
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.produto.nome} (-{self.quantidade_retirada})"