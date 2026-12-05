from django import forms
from .models import Agendamento, Retorno, Encaixe
from pacientes.models import Paciente
from .models import Compromisso

class AgendamentoForm(forms.ModelForm):

    class Meta:
        model = Agendamento

        fields = [
            'paciente',
            'dentista',
            'data',
            'horario_inicio',
            'duracao_minutos',
            'observacoes',
        ]

        widgets = {
            'paciente': forms.Select(attrs={
                'class': 'form-select',
            }),
            'dentista': forms.Select(attrs={
                'class': 'form-select',
            }),
            'data': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'horario_inicio': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'id': 'id_horario_inicio',
            }),
            'duracao_minutos': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 5,
                'step': 5,
                'id': 'id_duracao_minutos',
            }),
            'observacoes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['paciente'].queryset = (
            Paciente.objects
            .filter(ativo='ativo')
            .order_by('nome')
        )

        self.fields['paciente'].label_from_instance = (
            lambda paciente: paciente.nome
        )

    def clean(self):
        cleaned_data = super().clean()

        dentista = cleaned_data.get('dentista')
        data = cleaned_data.get('data')
        horario_inicio = cleaned_data.get('horario_inicio')
        duracao = cleaned_data.get('duracao_minutos')

        if not all([dentista, data, horario_inicio, duracao]):
            return cleaned_data

        if duracao <= 0:
            self.add_error(
                'duracao_minutos',
                'A duração deve ser maior que zero.'
            )
            return cleaned_data

        inicio_minutos = (
            horario_inicio.hour * 60
            + horario_inicio.minute
        )

        fim_minutos = inicio_minutos + duracao

        if fim_minutos > 24 * 60:
            self.add_error(
                'duracao_minutos',
                'O agendamento não pode ultrapassar o final do dia.'
            )
            return cleaned_data

        compromissos = Compromisso.objects.filter(
            dentista=dentista,
            comeca_em__lte=data,
            termina_em__gte=data
        )

        for compromisso in compromissos:

            if compromisso.dia_inteiro:
                self.add_error(
                    'horario_inicio',
                    f'O dentista possui compromisso durante todo o dia: {compromisso.titulo}.'
                )
                continue

            if not compromisso.horario_inicio or not compromisso.horario_fim:
                continue

            compromisso_inicio = (
                compromisso.horario_inicio.hour * 60
                + compromisso.horario_inicio.minute
            )

            compromisso_fim = (
                compromisso.horario_fim.hour * 60
                + compromisso.horario_fim.minute
            )

            if (
                inicio_minutos < compromisso_fim
                and fim_minutos > compromisso_inicio
            ):
                self.add_error(
                    'horario_inicio',
                    f'Horário indisponível! O dentista possui o compromisso "{compromisso.titulo}" das {compromisso.horario_inicio.strftime("%H:%M")} às {compromisso.horario_fim.strftime("%H:%M")}.'
                )

        return cleaned_data

class RetornoForm(forms.ModelForm):
    class Meta:
        model = Retorno

        fields = [
            'agendamento',
            'paciente',
            'dentista',
            'tipo_retorno',
            'meses',
            'data_especifica',
            'motivo_retorno',
        ]

        widgets = {
            'agendamento': forms.Select(attrs={
                'class': 'form-select',
            }),

            'paciente': forms.Select(attrs={
                'class': 'form-select',
            }),

            'dentista': forms.Select(attrs={
                'class': 'form-select',
            }),

            'tipo_retorno': forms.Select(attrs={
                'class': 'form-select',
            }),

            'meses': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Quantidade de meses',
                'min': 1,
            }),

            'data_especifica': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),

            'motivo_retorno': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Informe o motivo do retorno...',
            }),
        }

    def clean(self):

        cleaned_data = super().clean()

        tipo = cleaned_data.get('tipo_retorno')
        meses = cleaned_data.get('meses')
        data_especifica = cleaned_data.get('data_especifica')

        if tipo == Retorno.TipoRetorno.OUTRO:

            if not meses or meses <= 0:
                self.add_error(
                    'meses',
                    'Informe uma quantidade válida de meses.'
                )

        elif tipo == Retorno.TipoRetorno.DATA:

            if not data_especifica:
                self.add_error(
                    'data_especifica',
                    'Informe a data específica.'
                )

        elif tipo in [
            Retorno.TipoRetorno.UM_MES,
            Retorno.TipoRetorno.SEIS_MESES,
            Retorno.TipoRetorno.DOZE_MESES,
        ]:

            cleaned_data['meses'] = None
            cleaned_data['data_especifica'] = None

        return cleaned_data

class EncaixeForm(forms.ModelForm):

    class Meta:
        model = Encaixe

        fields = [
            'paciente',
            'dentista',
            'qualquer_data',
            'data_preferida',
            'turno_desejado',
            'plano',
            'urgente',
            'etiqueta',
            'observacao',
        ]

        widgets = {

            'paciente': forms.Select(attrs={
                'class': 'form-select',
            }),

            'dentista': forms.Select(attrs={
                'class': 'form-select',
            }),

            'qualquer_data': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),

            'data_preferida': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),

            'turno_desejado': forms.Select(attrs={
                'class': 'form-select',
            }),

            'plano': forms.Select(attrs={
                'class': 'form-select',
            }),

            'urgente': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),

            'etiqueta': forms.Select(attrs={
                'class': 'form-select',
            }),

            'observacao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'maxlength': 500,
                'placeholder': 'Observações sobre o encaixe...',
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        qualquer_data = cleaned_data.get('qualquer_data')
        data_preferida = cleaned_data.get('data_preferida')

        if not qualquer_data and not data_preferida:
            self.add_error(
                'data_preferida',
                'Informe a data preferida ou selecione qualquer data.'
            )

        if qualquer_data:
            cleaned_data['data_preferida'] = None

        return cleaned_data

class CompromissoForm(forms.ModelForm):

    class Meta:
        model = Compromisso

        fields = [
            'dentista',
            'titulo',
            'descricao',
            'dia_inteiro',
            'comeca_em',
            'horario_inicio',
            'termina_em',
            'horario_fim',
        ]

        widgets = {
            'comeca_em': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'termina_em': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'horario_inicio': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
            'horario_fim': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
            'titulo': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'dentista': forms.Select(attrs={
                'class': 'form-control'
            }),
            'dia_inteiro': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        dia_inteiro = self.data.get('dia_inteiro')

        if not self.is_bound:
            dia_inteiro = self.instance.dia_inteiro

        if dia_inteiro in ['on', True, 'True', '1']:
            self.fields['horario_inicio'].widget = forms.HiddenInput()
            self.fields['termina_em'].widget = forms.HiddenInput()
            self.fields['horario_fim'].widget = forms.HiddenInput()

    def clean(self):
        cleaned_data = super().clean()

        if cleaned_data.get('dia_inteiro'):
            cleaned_data['horario_inicio'] = None
            cleaned_data['termina_em'] = cleaned_data.get('comeca_em')
            cleaned_data['horario_fim'] = None

        return cleaned_data