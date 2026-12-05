from django import forms
from .models import ReceitaSemVinculo, Despesa, ReceitaSemVinculo

class ReceitaSemVinculoForm(forms.ModelForm):
    class Meta:
        model = ReceitaSemVinculo
        fields = [
            'descricao',
            'valor',
            'data_vencimento',
            'observacao',
            'comprovante',
            'pago',
        ]

        widgets = {
            'descricao': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Descrição da receita',
            }),
            'valor': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
            }),
            'data_vencimento': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'observacao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observações (opcional)',
            }),
            'comprovante': forms.ClearableFileInput(attrs={
                'class': 'form-control',
            }),
            'pago': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }

        labels = {
            'descricao': 'Descrição',
            'valor': 'Valor',
            'data_vencimento': 'Data de vencimento',
            'observacao': 'Observação',
            'comprovante': 'Comprovante',
            'pago': 'Receita recebida?',
        }

class DespesaForm(forms.ModelForm):

    class Meta:
        model = Despesa
        exclude = ['data_pagamento']

        widgets = {
            'data_vencimento': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'},
                format='%Y-%m-%d'
            ),
            'descricao': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'valor': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.01'}
            ),
            'categoria': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'caixa': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'meio_pagamento': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'observacao': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'comprovante': forms.ClearableFileInput(
                attrs={'class': 'form-control'}
            ),
            'despesa_repete': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
            'tipo_repeticao': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'recorrencia': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 1}
            ),
            'pago': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        despesa_repete = cleaned_data.get('despesa_repete')
        tipo_repeticao = cleaned_data.get('tipo_repeticao')
        recorrencia = cleaned_data.get('recorrencia')

        if despesa_repete:
            if not tipo_repeticao:
                self.add_error(
                    'tipo_repeticao',
                    'Selecione o tipo de repetição.'
                )

            if not recorrencia:
                self.add_error(
                    'recorrencia',
                    'Informe a quantidade de repetições.'
                )
            elif recorrencia < 2:
                self.add_error(
                    'recorrencia',
                    'A recorrência deve ser de pelo menos 2.'
                )

        else:
            cleaned_data['tipo_repeticao'] = None
            cleaned_data['recorrencia'] = None

        return cleaned_data