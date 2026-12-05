from django.views.generic import View, TemplateView, DetailView, ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic.edit import FormView
from django.db.models import Q
from django.db import transaction
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.http import JsonResponse
from .utils.pre_formatacao_dos_campos import Pre_Formatacao_Dos_Campos
from django.contrib.auth.forms import PasswordChangeForm
from .utils.permissions import PermissaoUsuarioMixin
from django.contrib.auth import  update_session_auth_hash, logout
from django.contrib.auth.models import User, Permission,  Group
from .services.axes import tempo_restante_bloqueio, limpar_tentativas_expiradas
from axes.handlers.proxy import AxesProxyHandler
from django.contrib.auth.views import LoginView as Django_LoginView
from django.shortcuts import redirect

from .models import Perfil, DentistaPerfil, HorarioAtendimento, IntervaloAtendimento
from .forms import UsuarioContaForm, PerfilForm, FotoPerfilForm, DentistaPerfilForm, UsuarioForm

nomes_aplicativos = {
    'Estoque': 'Estoque',
    'usuarios': 'Usuários',
    'admin': 'Administração',
    'contenttypes': 'Tipos de conteúdo',
    'agendamentos': 'Agendamentos',
    'pacientes': 'Pacientes',
    'consultas': 'Consultas',
}

def traduzir_permissao(permissao):
    traducoes_acoes = {
        'view': 'Visualizar',
        'add': 'Adicionar',
        'change': 'Alterar',
        'delete': 'Excluir',
    }

    acao = permissao.codename.split('_')[0]

    nome_acao = traducoes_acoes.get(
        acao,
        'Gerenciar'
    )

    modelo = permissao.content_type.model_class()

    if modelo:
        nome_modelo = modelo._meta.verbose_name
    else:
        nome_modelo = permissao.content_type.model

    return f'{nome_acao} {nome_modelo}'

class LoginView(Django_LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = False

    def dispatch(self, request, *args, **kwargs):
        limpar_tentativas_expiradas()

        if request.user.is_authenticated:
            if request.user.groups.exists():
                return redirect('redirecionar_pos_login')
            
            else:
                messages.error(request, "Você não tem grupo no sistema. Fale com o administrador.")
                logout(request)
                return redirect('login')

        if AxesProxyHandler.is_locked(request):
            restante_segundos = tempo_restante_bloqueio(request)
            minutos = restante_segundos // 60
            segundos = restante_segundos % 60
            messages.error(request, f"Conta bloqueada temporariamente. Tente novamente em {minutos:02d}:{segundos:02d} minutos devido a várias tentativas incorretas.")
            return self.get(request, *args, **kwargs)

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.set_expiry(0)
        return response

    def form_invalid(self, form):
        if AxesProxyHandler.is_locked(self.request):
            messages.error(self.request, "Conta bloqueada temporariamente. Tente novamente em 30 minutos.")
        else:
            messages.error(self.request, "Usuário ou senha incorretos. Tente novamente.")
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tempo_restante'] = tempo_restante_bloqueio(self.request)
        context['conta_bloqueada'] = AxesProxyHandler.is_locked(self.request)
        return context

# Redirecionar para tela inicial após login
class RedirecionarPosLoginView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):

        if request.user.is_authenticated and request.user.groups.exists():
            return redirect('agenda')

        return redirect('login')

class AlterarSenhaView(LoginRequiredMixin, FormView):
    template_name = 'registration/trocar_senha.html'
    form_class = PasswordChangeForm

    def get_success_url(self):
        return reverse_lazy('minha_conta')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        # Salva a nova senha e mantém a sessão ativa
        user = form.save()
        update_session_auth_hash(self.request, user)

        mensagem = "Senha alterada com sucesso."
        messages.success(self.request, mensagem)

        # Verifica se a requisição é AJAX
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({
                "sucesso": True,
                "mensagem": mensagem
            })

        return super().form_valid(form)

    def form_invalid(self, form):
        # Verifica se a requisição é AJAX
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [
                    str(mensagem) for mensagem in mensagens_erro
                ]

            return JsonResponse({
                "sucesso": False,
                "erros": erros
            }, status=400)

        return super().form_invalid(form)

class ListUsuariosView(PermissaoUsuarioMixin, ListView):
    model = User
    template_name = "desktop/usuario/list_usuarios.html"
    context_object_name = "usuarios"

    grupos_permitidos = ["Administrador"]
    permissao_codename = "view_user"
    permissao_app = "auth"

    def get_queryset(self):
        qs = super().get_queryset()
        termo = self.request.GET.get("q", "").strip()

        if termo:
            partes = termo.split()
            filtro = (Q(username__icontains=termo) | Q(first_name__icontains=termo) | Q(last_name__icontains=termo) | Q(email__icontains=termo))

            if len(partes) >= 2:
                filtro |= Q(first_name__icontains=partes[0], last_name__icontains=partes[-1])

            qs = qs.filter(filtro).distinct()

        grupo = self.request.GET.get("grupo")

        if grupo and grupo != "todos":
            qs = qs.filter(groups__name=grupo).distinct()

        status = self.request.GET.get("status", "ativos")

        if status == "ativos":
            qs = qs.filter(is_active=True)

        elif status == "inativos":
            qs = qs.filter(is_active=False)

        return self.preparar_usuarios(qs)

    def preparar_usuarios(self, queryset):
        for u in queryset:
            permissoes_grupo = Permission.objects.filter(group__user=u).distinct()
            u.total_permissoes = permissoes_grupo.count()
            permissoes_usuario = u.user_permissions.all()
            u.usadas = permissoes_usuario.filter(id__in=permissoes_grupo).count()

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["grupo_atual"] = self.request.GET.get("grupo", "todos")
        context["status_atual"] = self.request.GET.get("status", "ativos")
        query_params = self.request.GET.copy()

        if "page" in query_params:
            del query_params["page"]

        context["query_string"] = query_params.urlencode()
        context["grupos"] = ["Administrador", "Dentista", "Recepcionista"]

        return context

# Minha Conta
class MinhaContaView(LoginRequiredMixin, TemplateView):
    template_name = 'desktop/minha_conta/minha_conta.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        perfil, _ = Perfil.objects.get_or_create(user=self.request.user)
        dentista, _ = DentistaPerfil.objects.get_or_create(perfil=perfil)

        dados_formatados = {
            "cpf": Pre_Formatacao_Dos_Campos.cpf_formatado(perfil.cpf),
            "telefone": Pre_Formatacao_Dos_Campos.telefone_formatado(perfil.telefone),
            "whatsapp": Pre_Formatacao_Dos_Campos.telefone_formatado(perfil.whatsapp),
            "cep": Pre_Formatacao_Dos_Campos.cep_formatado(perfil.cep),
            "idade": Pre_Formatacao_Dos_Campos.calcular_idade(perfil.data_nascimento),
        }

        context.update({
            'perfil': perfil,
            'dentista': dentista,
            'dados_formatados': dados_formatados,
            'form': PasswordChangeForm(user=self.request.user)
        })

        return context

class UpdateMinhaContaView(LoginRequiredMixin, TemplateView):
    template_name = 'desktop/minha_conta/form_minha_conta.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        perfil, _ = Perfil.objects.get_or_create(user=self.request.user)

        if self.request.user.groups.filter(name__in=['Administrador', 'Dentista']).exists():
            dentista, _ = DentistaPerfil.objects.get_or_create(perfil=perfil)
            dentista_form = DentistaPerfilForm(instance=dentista)
        else:
            dentista_form = None

        context.update({
            'user_form': UsuarioContaForm(instance=self.request.user),
            'perfil_form': PerfilForm(instance=perfil),
            'foto_form': FotoPerfilForm(instance=perfil),
            'dentista_form': dentista_form,
        })

        return context

    def post(self, request, *args, **kwargs):
        perfil, _ = Perfil.objects.get_or_create(user=request.user)
        user_form = UsuarioContaForm(request.POST, instance=request.user)
        perfil_form = PerfilForm(request.POST, instance=perfil)
        foto_form = FotoPerfilForm(request.POST, request.FILES, instance=perfil)

        if request.user.groups.filter(name__in=['Administrador', 'Dentista']).exists():
            dentista, _ = DentistaPerfil.objects.get_or_create(perfil=perfil)
            dentista_form = DentistaPerfilForm(request.POST, instance=dentista)
        else:
            dentista_form = None

        forms_validos = [user_form.is_valid(), perfil_form.is_valid(), foto_form.is_valid()]

        if dentista_form is not None:
            forms_validos.append(dentista_form.is_valid())

        if all(forms_validos):
            user_form.save()
            perfil_form.save()
            foto_form.save()

            if dentista_form is not None:
                dentista_form.save()

            return redirect('minha_conta')

        return self.render_to_response({
            'user_form': user_form,
            'perfil_form': perfil_form,
            'foto_form': foto_form,
            'dentista_form': dentista_form,
        })

class DetailUsuarioView(PermissaoUsuarioMixin, DetailView):
    model = User
    template_name = 'desktop/usuario/detail_usuario.html'
    context_object_name = 'usuario'

    grupos_permitidos = ["Administrador"]
    permissao_codename = "view_user"
    permissao_app = "auth"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        usuario = self.object

        perfil = Perfil.objects.filter(
            user=usuario
        ).first()

        dentista = None

        if perfil:
            dentista = DentistaPerfil.objects.filter(
                perfil=perfil
            ).first()

        context['perfil'] = perfil
        context['dentista'] = dentista
        context['tem_atendimento'] = bool(dentista)

        context['dias_atendimento'] = (
            CreateUsuarioView().montar_dias_atendimento(dentista)
            if dentista else []
        )

        context['intervalo'] = (
            IntervaloAtendimento.objects.filter(
                dentista=dentista
            ).first()
            if dentista else None
        )

        context['grupos'] = usuario.groups.all()

        # Permissões individuais traduzidas
        permissoes = usuario.user_permissions.select_related(
            'content_type'
        ).order_by(
            'content_type__app_label',
            'content_type__model',
            'codename'
        )

        dados_permissoes = []

        for permissao in permissoes:

            app_label = permissao.content_type.app_label

            dados_permissoes.append({
                'id': permissao.id,
                'nome': traduzir_permissao(permissao),
                'app_label': app_label,
                'app_nome': nomes_aplicativos.get(
                    app_label,
                    app_label.replace('_', ' ').title()
                ),
            })

        context['permissoes_individuais'] = dados_permissoes

        return context

class DeleteUsuarioView(PermissaoUsuarioMixin, DeleteView):
    model = User
    template_name = 'desktop/usuario/delete_usuario.html'

    grupos_permitidos = ["Administrador"]
    permissao_codename = "delete_user"
    permissao_app = "auth"

    def get_success_url(self):
        return reverse_lazy('list_especialidade')

    def form_valid(self, form):
        usuario = self.object
        mensagem = "Usuário excluído com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

class CreateAtendimentoView(LoginRequiredMixin, View):
    def validar_atendimento(self, request):
        horarios = []

        for dia in range(7):
            ativo = request.POST.get(f'ativo_{dia}') == 'on'
            inicio = request.POST.get(f'inicio_{dia}') or None
            fim = request.POST.get(f'fim_{dia}') or None

            if ativo:
                if not inicio or not fim:
                    raise ValidationError(f'Informe o início e o fim do dia {dia}.')

                if inicio >= fim:
                    raise ValidationError(
                        f'O início deve ser anterior ao fim do dia {dia}.'
                    )

            horarios.append({
                'dia': dia,
                'ativo': ativo,
                'inicio': inicio if ativo else None,
                'fim': fim if ativo else None,
            })

        intervalo_inicio = request.POST.get('intervalo_inicio') or None
        intervalo_fim = request.POST.get('intervalo_fim') or None

        if bool(intervalo_inicio) != bool(intervalo_fim):
            raise ValidationError(
                'Informe o início e o fim do intervalo.'
            )

        if intervalo_inicio and intervalo_fim:

            if intervalo_inicio >= intervalo_fim:
                raise ValidationError(
                    'O início do intervalo deve ser anterior ao fim.'
                )

        return horarios, intervalo_inicio, intervalo_fim

    def salvar_atendimento(self, request, dentista):

        horarios, intervalo_inicio, intervalo_fim = (
            self.validar_atendimento(request)
        )

        for horario in horarios:

            HorarioAtendimento.objects.update_or_create(
                dentista=dentista,
                dia_semana=horario['dia'],
                defaults={
                    'ativo': horario['ativo'],
                    'horario_inicio': horario['inicio'],
                    'horario_fim': horario['fim'],
                }
            )

        if intervalo_inicio and intervalo_fim:

            IntervaloAtendimento.objects.update_or_create(
                dentista=dentista,
                defaults={
                    'horario_inicio': intervalo_inicio,
                    'horario_fim': intervalo_fim,
                }
            )

        else:

            IntervaloAtendimento.objects.filter(
                dentista=dentista
            ).delete()

    def remover_atendimento(self, dentista):

        HorarioAtendimento.objects.filter(
            dentista=dentista
        ).delete()

        IntervaloAtendimento.objects.filter(
            dentista=dentista
        ).delete()


class CreateUsuarioView(PermissaoUsuarioMixin, CreateAtendimentoView, CreateView):
    model = User
    form_class = UsuarioForm
    template_name = 'desktop/usuario/form_usuario.html'
    success_url = reverse_lazy('list_usuarios')

    grupos_permitidos = ["Administrador"]
    permissao_codename = "add_user"
    permissao_app = "auth"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Carrega os sete dias da semana para o template
        context['dias_atendimento'] = self.montar_dias_atendimento()

        context['horarios'] = {}
        context['intervalo'] = None

        return context

    def montar_dias_atendimento(self, dentista=None):

        dias = []

        horarios = {}

        if dentista:
            horarios = {
                h.dia_semana: h
                for h in dentista.horarios_atendimento.all()
            }

        for dia, nome in HorarioAtendimento.DiasSemana.choices:

            horario = horarios.get(dia)

            dias.append({
                'dia': dia,
                'nome': nome,
                'ativo': horario.ativo if horario else False,
                'inicio': (
                    horario.horario_inicio.strftime('%H:%M')
                    if horario and horario.horario_inicio else ''
                ),
                'fim': (
                    horario.horario_fim.strftime('%H:%M')
                    if horario and horario.horario_fim else ''
                ),
            })

        return dias

    @transaction.atomic
    def form_valid(self, form):

        grupo = form.cleaned_data['grupo']

        atendimento = grupo.name in [
            'Dentista',
            'Administrador'
        ]

        try:

            if atendimento:
                self.validar_atendimento(self.request)

            response = super().form_valid(form)

            usuario = self.object

            perfil, _ = Perfil.objects.get_or_create(
                user=usuario
            )

            if atendimento:

                dentista, _ = DentistaPerfil.objects.get_or_create(
                    perfil=perfil,
                    defaults={
                        'conselho_tipo': 'CRO',
                        'uf_conselho': 'AL',
                    }
                )

                self.salvar_atendimento(
                    self.request,
                    dentista
                )

            messages.success(
                self.request,
                'Usuário cadastrado com sucesso.'
            )

            return response

        except ValidationError as erro:

            form.add_error(None, erro)
            return self.form_invalid(form)

class UpdateUsuarioView(PermissaoUsuarioMixin, CreateAtendimentoView, UpdateView):
    model = User
    form_class = UsuarioForm
    template_name = 'desktop/usuario/form_usuario.html'
    success_url = reverse_lazy('list_usuarios')

    grupos_permitidos = ["Administrador"]
    permissao_codename = "change_user"
    permissao_app = "auth"

    def get_form(self, form_class=None):

        form = super().get_form(form_class)

        form.fields['password1'].required = False
        form.fields['password2'].required = False

        return form

    def montar_dias_atendimento(self, dentista=None):

        dias = []

        horarios = {}

        if dentista:
            horarios = {
                h.dia_semana: h
                for h in dentista.horarios_atendimento.all()
            }

        for dia, nome in HorarioAtendimento.DiasSemana.choices:

            horario = horarios.get(dia)

            dias.append({
                'dia': dia,
                'nome': nome,
                'ativo': horario.ativo if horario else False,
                'inicio': (
                    horario.horario_inicio.strftime('%H:%M')
                    if horario and horario.horario_inicio else ''
                ),
                'fim': (
                    horario.horario_fim.strftime('%H:%M')
                    if horario and horario.horario_fim else ''
                ),
            })

        return dias

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        perfil = Perfil.objects.filter(
            user=self.object
        ).first()

        dentista = None

        if perfil:
            dentista = DentistaPerfil.objects.filter(
                perfil=perfil
            ).first()

        context['tem_atendimento'] = bool(dentista)

        # IMPORTANTE: envia a variável que o template utiliza
        context['dias_atendimento'] = self.montar_dias_atendimento(
            dentista
        )

        context['horarios'] = {}

        context['intervalo'] = None

        if dentista:

            context['horarios'] = {
                horario.dia_semana: horario
                for horario in dentista.horarios_atendimento.all()
            }

            context['intervalo'] = IntervaloAtendimento.objects.filter(
                dentista=dentista
            ).first()

        return context

    def form_valid(self, form):

        grupo = form.cleaned_data['grupo']

        atendimento = grupo.name in [
            'Dentista',
            'Administrador'
        ]

        try:

            with transaction.atomic():

                if atendimento:
                    self.validar_atendimento(self.request)

                response = super().form_valid(form)

                usuario = self.object

                perfil, _ = Perfil.objects.get_or_create(
                    user=usuario
                )

                if atendimento:

                    dentista, _ = DentistaPerfil.objects.get_or_create(
                        perfil=perfil,
                        defaults={
                            'conselho_tipo': 'CRO',
                            'uf_conselho': 'AL',
                        }
                    )

                    self.salvar_atendimento(
                        self.request,
                        dentista
                    )

                else:

                    dentista = DentistaPerfil.objects.filter(
                        perfil=perfil
                    ).first()

                    if dentista:

                        self.remover_atendimento(dentista)

                        dentista.delete()

            messages.success(
                self.request,
                'Usuário atualizado com sucesso.'
            )

            return response

        except ValidationError as erro:

            form.add_error(None, erro)

            return self.form_invalid(form)

class PermissoesGrupoView(PermissaoUsuarioMixin, View):
    grupos_permitidos = ["Administrador"]
    permissao_codename = "view_user"
    permissao_app = "auth"

    def get(self, request, *args, **kwargs):

        grupo_id = request.GET.get("grupo_id")
        usuario_id = request.GET.get("usuario_id")

        grupo = get_object_or_404(Group, pk=grupo_id)

        permissoes = grupo.permissions.select_related(
            "content_type"
        ).order_by(
            "content_type__app_label",
            "content_type__model",
            "codename"
        )

        # Recupera permissões individuais do usuário
        permissoes_usuario = set()

        if usuario_id:
            usuario = get_object_or_404(User, pk=usuario_id)

            permissoes_usuario = set(
                usuario.user_permissions.values_list(
                    "id",
                    flat=True
                )
            )

        dados = []

        for permissao in permissoes:

            app_label = permissao.content_type.app_label

            dados.append({
                "id": permissao.id,
                "nome": traduzir_permissao(permissao),
                "app_label": app_label,
                "app_nome": nomes_aplicativos.get(
                    app_label,
                    app_label.replace('_', ' ').title()
                ),
                "selecionada": permissao.id in permissoes_usuario,
            })

        return JsonResponse({
            "permissoes": dados
        })