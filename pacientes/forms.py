from django import forms
from .models import Paciente, ResponsavelPaciente, DocumentoBrasil, DocumentoEstrangeiro, FotoTratamento
from django_select2.forms import Select2MultipleWidget
from django.forms import inlineformset_factory

from .models import Paciente, ResponsavelPaciente, DocumentoBrasil, DocumentoEstrangeiro, Debito, Orcamento, ItemOrcamento

class NaoInformadoMixin:
    campos_nao_informados = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for nome in self.campos_nao_informados:
            campo = self.fields.get(nome)

            if campo is None:
                continue

            campo.required = False

            if isinstance(campo, forms.ModelChoiceField):
                campo.empty_label = 'Não informado'

            elif isinstance(campo, forms.ChoiceField):
                escolhas = list(campo.choices)

                campo.choices = [
                    ('', 'Não informado')
                ] + [
                    (valor, rotulo)
                    for valor, rotulo in escolhas
                    if valor not in ('', None)
                ]


class ResponsavelForm(NaoInformadoMixin, forms.ModelForm):
    campos_nao_informados = ['codigo_pais_celular']

    class Meta:
        model = ResponsavelPaciente
        fields = [
            'nome', 'email', 'data_nascimento', 'celular', 'codigo_pais_celular', 'obsevacao',
        ]

        widgets = {
            'data_nascimento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['data_nascimento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']

class Documento_BrasilForm(NaoInformadoMixin, forms.ModelForm):
    campos_nao_informados = ['estado']

    class Meta:
        model = DocumentoBrasil
        fields = [
            'cpf', 'rg', 'cpf_responsavel', 'cep', 'rua', 'numero', 'complemento', 'bairro', 'cidade', 'estado'
        ]

class Documento_EstrangeiroForm(NaoInformadoMixin, forms.ModelForm):
    campos_nao_informados = ['pais_origem']

    class Meta:
        model = DocumentoEstrangeiro
        fields = [
            'documento',
            'documento_responsavel',
            'pais_origem',
            'rua',
            'numero',
            'complemento',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['pais_origem'].queryset = (
            self.fields['pais_origem'].queryset.exclude(nome='Brasil')
        )

class PacienteForm(NaoInformadoMixin, forms.ModelForm):
    campos_nao_informados = ['sexo', 'codigo_pais_celular', 'como_chegou_paciente', 'plano_paciente']
    
    class Meta:
        model = Paciente
        fields = [
            'foto',
            'nome',
            'tipo_documento',
            'sexo',
            'data_nascimento',
            'celular',
            'ativo',
            'email',
            'numero_prontuario',
            'codigo_pais_celular',
            'como_chegou_paciente',
            'etiquetas',
            'plano_paciente',
        ]

        widgets = {
            'etiquetas': Select2MultipleWidget(
                attrs={
                    'class': 'form-control',
                    'style': 'width: 100%;',
                }
            ),
            'data_nascimento': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                },
                format='%Y-%m-%d',
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['data_nascimento'].input_formats = [
            '%Y-%m-%d',
            '%d/%m/%Y',
        ]

        # =========================================================
        # CONDIÇÃO: CRIAÇÃO vs EDIÇÃO
        # =========================================================
        if not self.instance.pk:
            # Novo paciente: Oculta/remove o campo no form
            # (o valor do modelo utilizará o default='ativo')
            if 'ativo' in self.fields:
                del self.fields['ativo']
        # =========================================================

        # Tipo de documento selecionado
        if self.is_bound:
            tipo_documento = self.data.get(
                'tipo_documento',
                'b',
            )
        else:
            tipo_documento = (
                self.instance.tipo_documento or 'b'
            )

        self.tipo_documento = tipo_documento

        # Formset dos responsáveis
        ResponsavelFormSet = inlineformset_factory(
            Paciente,
            ResponsavelPaciente,
            form=ResponsavelForm,
            extra=1,
            can_delete=True,
        )

        self.responsavel_formset = ResponsavelFormSet(
            data=self.data if self.is_bound else None,
            files=self.files if self.is_bound else None,
            instance=self.instance,
            prefix='responsavel',
        )

        # Documento brasileiro
        documento_brasil = getattr(
            self.instance,
            'documento_brasil',
            None,
        )

        self.documento_brasil_form = Documento_BrasilForm(
            data=self.data if self.is_bound else None,
            instance=documento_brasil,
            prefix='brasil',
        )

        # Documento estrangeiro
        documento_estrangeiro = getattr(
            self.instance,
            'documento_estrangeiro',
            None,
        )

        self.documento_estrangeiro_form = Documento_EstrangeiroForm(
            data=self.data if self.is_bound else None,
            instance=documento_estrangeiro,
            prefix='estrangeiro',
        )

    def is_valid(self):
        # Valida o formulário principal
        paciente_valido = super().is_valid()

        # Valida o responsável
        responsavel_valido = (
            self.responsavel_formset.is_valid()
        )

        # Valida somente o documento selecionado
        if self.tipo_documento == 'b':
            documento_valido = (
                self.documento_brasil_form.is_valid()
            )
        elif self.tipo_documento == 'e':
            documento_valido = (
                self.documento_estrangeiro_form.is_valid()
            )
        else:
            documento_valido = False
            self.add_error(
                'tipo_documento',
                'Selecione um tipo de documento válido.',
            )

        valido = (
            paciente_valido
            and responsavel_valido
            and documento_valido
        )

        return valido

    def save(self, commit=True):
        # Salva o paciente apenas uma vez
        paciente = super().save(commit=commit)

        if not commit:
            return paciente

        # Salva os responsáveis associados
        self.responsavel_formset.instance = paciente
        self.responsavel_formset.save()

        if self.tipo_documento == 'b':
            # Remove documento estrangeiro anterior
            DocumentoEstrangeiro.objects.filter(paciente=paciente).delete()

            documento = self.documento_brasil_form.save(commit=False)
            documento.paciente = paciente
            documento.save()
            self.documento_brasil_form.save_m2m()

        elif self.tipo_documento == 'e':
            # Remove documento brasileiro anterior
            DocumentoBrasil.objects.filter(
                paciente=paciente
            ).delete()

            documento = self.documento_estrangeiro_form.save(
                commit=False
            )
            documento.paciente = paciente
            documento.save()
            self.documento_estrangeiro_form.save_m2m()

        return paciente


class FotoTratamentoForm(forms.ModelForm):

    class Meta:
        model = FotoTratamento
        fields = ['foto', 'titulo', 'descricao']

        widgets = {
            'foto': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Digite o título da foto'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descrição do tratamento'
            }),
        }


class OrcamentoForm(forms.ModelForm):

    class Meta:
        model = Orcamento
        fields = [
            'paciente',
            'descricao',
            'responsavel_orcamento',
            'data',
            'plano',
            'dentista',
            'valor_entrada',
            'desconto_tipo',
            'desconto',
        ]

        widgets = {
            'paciente': forms.HiddenInput(),

            'descricao': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Descrição do orçamento'
            }),

            'responsavel_orcamento': forms.Select(attrs={
                'class': 'form-select'
            }),

            'data': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'readonly': True
            }),

            'plano': forms.Select(attrs={
                'class': 'form-select'
            }),

            'dentista': forms.Select(attrs={
                'class': 'form-select'
            }),

            'valor_entrada': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),

            'desconto_tipo': forms.Select(attrs={
                'class': 'form-select'
            }),

            'desconto': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
        }


class ItemOrcamentoForm(forms.ModelForm):

    class Meta:
        model = ItemOrcamento
        fields = [
            'dente_regiao',
            'tratamento',
            'valor',
        ]

        widgets = {
            'dente_regiao': forms.Select(attrs={
                'class': 'form-select'
            }),

            'tratamento': forms.Select(attrs={
                'class': 'form-select'
            }),

            'valor': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
        }


ItemOrcamentoFormSet = inlineformset_factory(
    Orcamento,
    ItemOrcamento,
    form=ItemOrcamentoForm,
    extra=0,
    can_delete=True,
)

class QuitarDebitoForm(forms.Form):
    tipo_pagamento = forms.ChoiceField(
        label='Forma de pagamento',
        choices=Debito.TipoPagamento.choices,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    observacao = forms.CharField(
        label='Observação',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Observações sobre o recebimento...'
        })
    )

class RespostaAnamneseForm(forms.Form):
    def __init__(self, *args, preenchimento=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.perguntas = preenchimento.anamnese.perguntas.all()

        for pergunta in self.perguntas:
            nome = f'pergunta_{pergunta.id}'

            if pergunta.tipo_resposta in ['SNS', 'SNST']:
                self.fields[nome] = forms.ChoiceField(
                    label=pergunta.pergunta,
                    choices=[
                        ('S', 'Sim'),
                        ('N', 'Não'),
                        ('NS', 'Não sei'),
                    ],
                    widget=forms.RadioSelect,
                    required=True
                )

            elif pergunta.tipo_resposta == 'LD':
                self.fields[nome] = forms.ChoiceField(
                    label=pergunta.pergunta,
                    choices=[
                        ('E', 'Esquerda'),
                        ('D', 'Direita'),
                        ('NS', 'Não sei'),
                    ],
                    widget=forms.RadioSelect,
                    required=True
                )

            else:
                self.fields[nome] = forms.CharField(
                    label=pergunta.pergunta,
                    widget=forms.Textarea(attrs={
                        'rows': 3,
                        'class': 'form-control'
                    }),
                    required=True
                )

            if pergunta.tipo_resposta == 'SNST':
                self.fields[f'texto_{pergunta.id}'] = forms.CharField(
                    label=pergunta.texto_auxiliar or 'Observações',
                    widget=forms.Textarea(attrs={'rows': 2}),
                    required=False
                )
