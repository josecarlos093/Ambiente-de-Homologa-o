from django import forms
from django.contrib.auth.models import User, Group, Permission
from .models import Perfil, DentistaPerfil

class UsuarioForm(forms.ModelForm):

    password1 = forms.CharField(
        label="Senha",
        required=True,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Digite a senha"
        })
    )

    password2 = forms.CharField(
        label="Confirmar senha",
        required=True,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Confirme a senha"
        })
    )

    grupo = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        required=True,
        empty_label="Selecione um grupo",
        widget=forms.Select(attrs={
            "class": "form-select",
            "id": "id_grupo"
        })
    )

    permissoes = forms.ModelMultipleChoiceField(
        queryset=Permission.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Permissões"
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
        ]

        widgets = {
            "username": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Digite o usuário"
            }),
            "first_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Digite o primeiro nome"
            }),
            "last_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Digite o último nome"
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Digite o e-mail"
            }),
            "is_active": forms.Select(
                choices=[
                    (True, "Ativo"),
                    (False, "Inativo"),
                ],
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        grupo = None

        # Grupo enviado pelo formulário
        if self.is_bound:
            grupo_id = self.data.get("grupo")

            if grupo_id:
                grupo = Group.objects.filter(
                    pk=grupo_id
                ).first()

        # Grupo atual na edição
        elif self.instance and self.instance.pk:
            grupo = self.instance.groups.first()

            if grupo:
                self.fields["grupo"].initial = grupo

        if grupo:
            permissoes_grupo = grupo.permissions.select_related(
                "content_type"
            ).order_by(
                "content_type__app_label",
                "name"
            )

            self.fields["permissoes"].queryset = permissoes_grupo

            # Marca as permissões já selecionadas na edição
            if self.instance and self.instance.pk:
                self.fields["permissoes"].initial = (
                    self.instance.user_permissions.filter(
                        pk__in=permissoes_grupo.values_list(
                            "pk", flat=True
                        )
                    )
                )

    def clean(self):
        cleaned_data = super().clean()

        senha = cleaned_data.get("password1")
        confirmar = cleaned_data.get("password2")
        grupo = cleaned_data.get("grupo")

        if senha and senha != confirmar:
            self.add_error(
                "password2",
                "As senhas não coincidem."
            )

        # Senha obrigatória apenas no cadastro
        if not self.instance.pk and not senha:
            self.add_error(
                "password1",
                "Informe uma senha."
            )

        permissoes = cleaned_data.get("permissoes")

        if grupo and permissoes:
            permissoes_grupo = grupo.permissions.values_list(
                "id",
                flat=True
            )

            if any(p.id not in permissoes_grupo for p in permissoes):
                self.add_error(
                    "permissoes",
                    "Existem permissões que não pertencem ao grupo."
                )

        return cleaned_data

    def save(self, commit=True):
        usuario = super().save(commit=False)

        senha = self.cleaned_data.get("password1")

        # Não altera a senha quando estiver vazia na edição
        if senha:
            usuario.set_password(senha)

        if commit:
            usuario.save()
            self.save_m2m()

            grupo = self.cleaned_data["grupo"]

            usuario.groups.set([grupo])

            usuario.user_permissions.set(
                self.cleaned_data["permissoes"]
            )

        return usuario



# Minha conta
class FotoPerfilForm(forms.ModelForm):
    class Meta:
        model = Perfil
        fields = ['foto']
    
class UsuarioContaForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

class PerfilForm(forms.ModelForm):

    class Meta:
        model = Perfil
        exclude = ['user']
        widgets = {
            'sexo': forms.Select(attrs={'class': 'form-select'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control'}),
            'data_nascimento': forms.DateInput(format='%Y-%m-%d',attrs={'class': 'form-control', 'type': 'date'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'whatsapp': forms.TextInput(attrs={'class': 'form-control'}),
            'codigo_pais_telefone': forms.Select(attrs={'class': 'form-select'}),
            'codigo_pais_whatsapp': forms.Select(attrs={'class': 'form-select'}),
            'cep': forms.TextInput(attrs={'class': 'form-control'}),
            'rua': forms.TextInput(attrs={'class': 'form-control'}),
            'numero': forms.TextInput(attrs={'class': 'form-control'}),
            'complemento': forms.TextInput(attrs={'class': 'form-control'}),
            'bairro': forms.TextInput(attrs={'class': 'form-control'}),
            'cidade': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }

class DentistaPerfilForm(forms.ModelForm):
    class Meta:
        model = DentistaPerfil
        exclude = ['perfil'] 
        widgets = {
            'conselho_tipo': forms.Select(attrs={'class': 'form-select'}),
            'numero_conselho': forms.TextInput(attrs={'class': 'form-control'}),
            'uf_conselho': forms.Select(attrs={'class': 'form-select'}),
        }


class HorarioDiaForm(forms.Form):

    ativo = forms.BooleanField(
        required=False,
        initial=True
    )

    inicio = forms.TimeField(
        required=False,
        input_formats=['%H:%M'],
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )

    fim = forms.TimeField(
        required=False,
        input_formats=['%H:%M'],
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )

    def clean(self):
        cleaned_data = super().clean()

        ativo = cleaned_data.get('ativo')
        inicio = cleaned_data.get('inicio')
        fim = cleaned_data.get('fim')

        if ativo:
            if not inicio or not fim:
                raise forms.ValidationError(
                    'Informe o início e o fim do atendimento.'
                )

            if inicio >= fim:
                raise forms.ValidationError(
                    'O início deve ser anterior ao fim.'
                )

        return cleaned_data


class IntervaloAtendimentoForm(forms.Form):

    inicio = forms.TimeField(
        required=False,
        input_formats=['%H:%M'],
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )

    fim = forms.TimeField(
        required=False,
        input_formats=['%H:%M'],
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )

    def clean(self):
        cleaned_data = super().clean()

        inicio = cleaned_data.get('inicio')
        fim = cleaned_data.get('fim')

        if bool(inicio) != bool(fim):
            raise forms.ValidationError(
                'Informe o início e o fim do intervalo.'
            )

        if inicio and fim and inicio >= fim:
            raise forms.ValidationError(
                'O início do intervalo deve ser anterior ao fim.'
            )

        return cleaned_data
