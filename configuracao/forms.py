from django import forms
from django.core.exceptions import ValidationError
from .models import DadosClinica, Categoria, Cadeira, Etiqueta, ComoChegouPaciente, Caixa, Especialidade, Tratamento, Plano, Anamnese, PerguntaAnamnese

class DadosClinicaForm(forms.ModelForm):
    class Meta:
        model = DadosClinica

        fields = [
            'nome', 'nome_comunicacoes', 'responsavel', 'cnpj', 'logo', 'horario_inicio', 'horario_fim', 'email',  'telefone', 'celular', 'cep', 'rua', 'numero', 'complemento', 'bairro', 'cidade', 'estado',
        ]

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'nome_comunicacoes': forms.TextInput(attrs={'class': 'form-control'}),
            'responsavel': forms.TextInput(attrs={'class': 'form-control'}),
            'cnpj': forms.TextInput(attrs={'class': 'form-control'}),
            'logo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'horario_inicio': forms.TimeInput(format='%H:%M', attrs={'class': 'form-control', 'type': 'time'}),
            'horario_fim': forms.TimeInput(format='%H:%M', attrs={'class': 'form-control', 'type': 'time'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'celular': forms.TextInput(attrs={'class': 'form-control'}),
            'cep': forms.TextInput(attrs={'class': 'form-control'}),
            'rua': forms.TextInput(attrs={'class': 'form-control'}),
            'numero': forms.TextInput(attrs={'class': 'form-control'}),
            'complemento': forms.TextInput(attrs={'class': 'form-control'}),
            'bairro': forms.TextInput(attrs={'class': 'form-control'}),
            'cidade': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        choices_estado = [choice for choice in self.fields['estado'].choices if choice[0] != '']
        self.fields['estado'].choices = [('', 'Selecione o estado'), *choices_estado]

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nome']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'})
        }

class CadeiraForm(forms.ModelForm):
    class Meta:
        model = Cadeira
        fields = ['nome', 'padrao', 'status']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'})
    }

    def clean(self):
        cleaned_data = super().clean()
        nome = cleaned_data.get("nome")
        padrao = cleaned_data.get("padrao")

        if nome:
            qs = Cadeira.objects.filter(nome__iexact=nome)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError({"nome": "Já existe uma cadeira com esse nome."})

        if padrao is False: 
            qs_padrao = Cadeira.objects.filter(padrao=True)
            if self.instance.pk:
                qs_padrao = qs_padrao.exclude(pk=self.instance.pk)
            if not qs_padrao.exists():
                raise ValidationError("Deve existir pelo menos uma cadeira padrão.")

        return cleaned_data

class EtiquetaForm(forms.ModelForm):
    class Meta:
        model = Etiqueta
        fields = ['nome', 'cor']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'cor': forms.TextInput(attrs={'type': 'color', 'class': 'form-control form-control-color'})}

class ComoChegouForm(forms.ModelForm):
    class Meta:
        model = ComoChegouPaciente
        fields = ['nome']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'})
            }

class CaixaForm(forms.ModelForm):
    class Meta:
        model = Caixa
        fields = ['nome', 'padrao', 'status']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'})
    }

    def clean(self):
        cleaned_data = super().clean()
        nome = cleaned_data.get("nome")
        padrao = cleaned_data.get("padrao")

        if nome:
            qs = Caixa.objects.filter(nome__iexact=nome)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError({"nome": "Já existe uma caixa com esse nome."})

        if padrao is False: 
            qs_padrao = Caixa.objects.filter(padrao=True)
            if self.instance.pk:
                qs_padrao = qs_padrao.exclude(pk=self.instance.pk)
            if not qs_padrao.exists():
                raise ValidationError("Deve existir pelo menos uma caixa padrão.")

        return cleaned_data

class EspecialidadeForm(forms.ModelForm):
    class Meta:
        model = Especialidade
        fields = ['nome']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'})
            }

class TratamentoForm(forms.ModelForm):
    class Meta:
        model = Tratamento
        fields = ['especialidades', 'nome', 'valor', 'custo', 'ativo']

        widgets = {
            'especialidades': forms.SelectMultiple(attrs={'class': 'form-select'}),
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.00'}),
            'custo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.00'}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

        widgets = {
            'especialidades': forms.CheckboxSelectMultiple(),
        }

class PlanoForm(forms.ModelForm):
    class Meta:
        model = Plano
        fields = ['nome', 'padrao']

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'padrao': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

class AnamneseForm(forms.ModelForm):
    class Meta:
        model = Anamnese
        fields = ['nome']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
        }

class PerguntaAnamneseForm(forms.ModelForm):
    class Meta:
        model = PerguntaAnamnese
        fields = ["pergunta", "tipo_resposta", "texto_auxiliar", "alerta", "mensagem_alerta", "resposta_alerta"]
        widgets = {
                    'pergunta': forms.TextInput(attrs={'class': 'form-control'}),
                    'tipo_resposta': forms.Select(attrs={'class': 'form-control'}),
                    'texto_auxiliar': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
                    'alerta': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
                    'mensagem_alerta': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
                    'resposta_alerta': forms.Select(attrs={'class': 'form-control'}),
                }

    def clean(self):
        cleaned_data = super().clean()

        tipo = cleaned_data.get("tipo_resposta")
        texto_auxiliar = cleaned_data.get("texto_auxiliar")
        alerta = cleaned_data.get("alerta")
        mensagem_alerta = cleaned_data.get("mensagem_alerta")
        resposta_alerta = cleaned_data.get("resposta_alerta")

        if (
            tipo != PerguntaAnamnese.TipoResposta.SIM_NAO_NAO_SEI_TEXTO
            and texto_auxiliar
        ):
            self.add_error(
                "texto_auxiliar",
                "Este campo só pode ser preenchido para o tipo 'Sim/Não/Não Sei + Texto'."
            )

        if alerta and not mensagem_alerta:
            self.add_error(
                "mensagem_alerta",
                "Informe a mensagem do alerta."
            )

        if alerta and not resposta_alerta:
            self.add_error(
                "resposta_alerta",
                "Escolha se o alerta será exibido quando a resposta for Sim ou Não."
            )

        if not alerta:
            cleaned_data["mensagem_alerta"] = ""
            cleaned_data["resposta_alerta"] = ""

        return cleaned_data



import re

from django import forms
from django.core.exceptions import ValidationError
from django.template import Template, TemplateSyntaxError

from .models import Contrato, ModeloContrato


class ModeloContratoForm(forms.ModelForm):

    class Meta:
        model = ModeloContrato
        fields = [
            'nome',
            'padrao',
            'texto',
        ]

        widgets = {
            'nome': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nome do modelo de contrato'
            }),

            'padrao': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }


class ContratoForm(forms.ModelForm):

    class Meta:
        model = Contrato
        fields = [
            'modelo',
            'paciente',
            'orcamento'
        ]

    def clean(self):

        cleaned_data = super().clean()

        modelo = cleaned_data.get('modelo')

        if not modelo:
            return cleaned_data

        variaveis_obrigatorias = [
            'nome_paciente',
            'nome_contratante',
            'cpf_contratante',
            'endereco_contratante',
            'bairro_contratante',
            'cep_contratante',
            'cidade_contratante',
            'nome_contratada',
            'cpf_cnpj_contratada',
            'cidade_contratada',
            'descricao_dos_tratamentos',
            'valor_contrato',
        ]

        try:
            Template(modelo.texto)

        except TemplateSyntaxError as e:
            raise ValidationError(
                f'Erro na estrutura do modelo: {e}'
            )

        variaveis_utilizadas = set(
            re.findall(
                r'{{\s*(\w+)',
                modelo.texto
            )
        )

        faltantes = [
            campo
            for campo in variaveis_obrigatorias
            if campo not in variaveis_utilizadas
        ]

        if faltantes:
            raise ValidationError(
                'O modelo de contrato está incompleto. '
                'Adicione as seguintes variáveis: '
                + ', '.join(faltantes)
            )

        paciente = cleaned_data.get('paciente')
        orcamento = cleaned_data.get('orcamento')

        if paciente and orcamento:

            if orcamento.paciente_id != paciente.pk:

                self.add_error(
                    'orcamento',
                    'O orçamento selecionado não pertence ao paciente.'
                )

        return cleaned_data
