from django import forms
from django.core.exceptions import ValidationError

from .models import ProdutoEstoque, RetiradaEstoque

class ProdutoEstoqueForm(forms.ModelForm):

    class Meta:
        model = ProdutoEstoque
        fields = [
            "nome",
            "quantidade_atual",
            "quantidade_ideal",
        ]

        widgets = {
            "nome": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Nome do produto",
                }
            ),
            "quantidade_atual": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0,
                }
            ),
            "quantidade_ideal": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0,
                }
            ),
        }

    def clean_nome(self):
        nome = self.cleaned_data.get("nome")

        if not nome:
            return nome

        nome = nome.strip()

        produtos = ProdutoEstoque.objects.filter(
            nome__iexact=nome
        )

        # Permite editar o próprio produto
        if self.instance.pk:
            produtos = produtos.exclude(
                pk=self.instance.pk
            )

        if produtos.exists():
            raise ValidationError(
                "Já existe um produto cadastrado com este nome."
            )

        return nome


class RetiradaEstoqueForm(forms.ModelForm):

    class Meta:
        model = RetiradaEstoque

        fields = [
            "quantidade_retirada",
            "autorizado_por",
        ]

        widgets = {
            "quantidade_retirada": forms.NumberInput(attrs={"class": "form-control", "min": 1, "placeholder": "Quantidade"}),
            "autorizado_por": forms.Select(attrs={"class": "form-control"}),
        }

        labels = {
            "quantidade_retirada": "Quantidade a retirar",
            "autorizado_por": "Autorizado por",
        }

    def __init__(
        self,
        *args,
        produto=None,
        usuario=None,
        **kwargs
    ):
        super().__init__(*args, **kwargs)

        self.produto = produto
        self.usuario = usuario
        self.fields["autorizado_por"].empty_label = "Selecione o responsável"

    def clean_quantidade_retirada(self):
        quantidade = self.cleaned_data.get(
            "quantidade_retirada"
        )

        if quantidade is None:
            return quantidade

        if quantidade <= 0:
            raise ValidationError(
                "A quantidade deve ser maior que zero."
            )

        if self.produto is None:
            raise ValidationError(
                "Produto não informado."
            )

        if quantidade > self.produto.quantidade_atual:
            raise ValidationError(
                f"Estoque insuficiente. "
                f"Disponível: {self.produto.quantidade_atual}."
            )

        return quantidade

    def save(self, commit=True):
        retirada = super().save(commit=False)

        # Produto selecionado pela URL
        retirada.produto = self.produto

        # Usuário que realizou a retirada
        retirada.retirado_por = self.usuario

        if commit:
            retirada.save()

        return retirada