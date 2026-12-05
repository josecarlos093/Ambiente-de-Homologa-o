import io
from django.views.generic import View, FormView, ListView, DetailView, CreateView, UpdateView, DeleteView
from usuarios.utils.pre_formatacao_dos_campos import Pre_Formatacao_Dos_Campos
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django import forms
from decimal import Decimal
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction
from django.http import HttpResponseRedirect, JsonResponse, HttpResponse
from django.contrib import messages
from usuarios.utils.permissions import PermissaoUsuarioMixin
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum
from PIL import Image
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from .forms import PacienteForm, OrcamentoForm, ItemOrcamentoFormSet, FotoTratamentoForm, RespostaAnamneseForm
from .models import Paciente, Etiqueta , Orcamento, ItemOrcamento, FotoTratamento, Tratamento,  Anamnese, PreenchimentoAnamnese, RespostaAnamnese, Debito

# Paciente
class ListPacienteView(PermissaoUsuarioMixin, ListView):
    model = Paciente
    form_class = PacienteForm
    template_name = "desktop/paciente/base_paciente/list_paciente.html"
    context_object_name = "pacientes"

    permissao_codename = "view_paciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
            queryset = (Paciente.objects.select_related('codigo_pais_celular', 'plano_paciente', 'documento_brasil', 'documento_estrangeiro').prefetch_related('etiquetas').order_by('nome'))
            
            status = self.request.GET.get('status', 'ativo')

            if status == 'ativo':
                queryset = queryset.filter(ativo='ativo')
            elif status == 'inativo':
                queryset = queryset.filter(ativo='inativo')
            elif status == 'todos':
                pass
            else:
                queryset = queryset.filter(ativo='ativo')

            etiqueta = self.request.GET.get('etiqueta')
            if etiqueta:
                queryset = queryset.filter(etiquetas__id=etiqueta)

            busca = self.request.GET.get('busca', '').strip()
            if busca:
                busca_normal = busca
                busca_limpa = (busca.replace('.', '') .replace('-', '') .replace('/', '') .replace(' ', ''))

                queryset = queryset.filter(Q(nome__icontains=busca_normal) | Q(documento_brasil__cpf__icontains=busca_normal) | Q(documento_brasil__cpf__icontains=busca_limpa) | Q(documento_estrangeiro__documento__icontains=busca_normal) | Q(documento_estrangeiro__documento__icontains=busca_limpa))

            return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['etiquetas'] = (Etiqueta.objects.all().order_by('nome'))
        context['filtro_status'] = (self.request.GET.get('status', 'ativo'))
        context['filtro_etiqueta'] = (self.request.GET.get('etiqueta', ''))
        context['filtro_busca'] = (self.request.GET.get('busca', ''))

        for paciente in context['pacientes']:
            paciente.celular_formatado = (Pre_Formatacao_Dos_Campos.telefone_formatado(paciente.celular, paciente.codigo_pais_celular))

            if (hasattr(paciente, 'documento_brasil') and paciente.documento_brasil):
                paciente.cpf_formatado = (Pre_Formatacao_Dos_Campos.cpf_formatado(paciente.documento_brasil.cpf))

            elif (hasattr(paciente, 'documento_estrangeiro') and paciente.documento_estrangeiro):
                paciente.cpf_formatado = (paciente.documento_estrangeiro.documento)

            else:
                paciente.cpf_formatado = "Não informado"

        return context

class CreatePacienteView(PermissaoUsuarioMixin, CreateView):
    model = Paciente
    form_class = PacienteForm
    template_name = ('desktop/paciente/base_paciente/form_paciente.html')
    success_url = reverse_lazy('list_pacientes')

    permissao_codename = "add_paciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        form = context['form']

        context['responsavel_formset'] = (form.responsavel_formset)
        context['documento_brasil_form'] = (form.documento_brasil_form)
        context['documento_estrangeiro_form'] = (form.documento_estrangeiro_form)

        return context

    def form_valid(self, form):
        try:
            self.object = form.save()
            messages.success(self.request, 'Paciente cadastrado com sucesso.')

            return HttpResponseRedirect(self.get_success_url())

        except Exception as erro:
            raise

    def form_invalid(self, form):
        return super().form_invalid(form)

class UpdatePacienteView(PermissaoUsuarioMixin, UpdateView):
    model = Paciente
    form_class = PacienteForm
    template_name = ('desktop/paciente/base_paciente/form_paciente.html')
    success_url = reverse_lazy('list_pacientes')

    permissao_codename = "change_paciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        form = context['form']

        context['responsavel_formset'] = (form.responsavel_formset)
        context['documento_brasil_form'] = (form.documento_brasil_form)
        context['documento_estrangeiro_form'] = (form.documento_estrangeiro_form)

        return context

    def form_valid(self, form):
        try:
            self.object = form.save()
            messages.success(self.request, 'Paciente atualizado com sucesso.')

            return HttpResponseRedirect(self.get_success_url())

        except Exception as erro:
            raise

    def form_invalid(self, form):
        return super().form_invalid(form)

class DeletePacienteView(PermissaoUsuarioMixin, DeleteView):
    model = Paciente
    template_name = "desktop/paciente/base_paciente/delete_paciente.html"
    success_url = reverse_lazy('list_paciente')

    permissao_codename = "delete_paciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        messages.success(self.request, 'Paciente excluído com sucesso.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Não foi possível excluir o paciente.')
        return super().form_invalid(form)

class DetailFichaPacienteView(DetailView):
    model = Paciente
    template_name = "desktop/paciente/base_paciente/detail_ficha_paciente.html"
    context_object_name = "paciente"

    permissao_codename = "view_paciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        paciente = context['paciente']
        paciente.celular_formatado = (Pre_Formatacao_Dos_Campos.telefone_formatado(paciente.celular, paciente.codigo_pais_celular))

        if hasattr(paciente, 'documento_brasil') and paciente.documento_brasil:
            paciente.cpf_formatado = (Pre_Formatacao_Dos_Campos.cpf_formatado(paciente.documento_brasil.cpf))

        elif hasattr(paciente, 'documento_estrangeiro') and paciente.documento_estrangeiro:
            paciente.cpf_formatado = (paciente.documento_estrangeiro.documento)

        else:
            paciente.cpf_formatado = "Não informado"

        preenchimentos = (PreenchimentoAnamnese.objects.filter(paciente=paciente, status='CON').select_related('anamnese').prefetch_related('respostas__pergunta').order_by('anamnese_id', '-data_conclusao', '-pk'))

        ultimos_preenchimentos = {}
        alertas = []

        for preenchimento in preenchimentos:
            anamnese_id = preenchimento.anamnese_id

            if anamnese_id in ultimos_preenchimentos:
                continue

            ultimos_preenchimentos[anamnese_id] = preenchimento

            for resposta in preenchimento.respostas.all():
                if resposta.gerar_alerta:
                    alertas.append({'anamnese': preenchimento.anamnese, 'preenchimento': preenchimento, 'resposta': resposta, 'pergunta': resposta.pergunta, 'mensagem': resposta.mensagem_alerta})

        context['alertas'] = alertas
        context['total_alertas'] = len(alertas)

        return context

class DetailSobrePacienteView(PermissaoUsuarioMixin, DetailView):
    model = Paciente
    template_name = "desktop/paciente/base_paciente/detail_paciente.html"
    context_object_name = "paciente"

    permissao_codename = "view_paciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paciente = context["paciente"]

        paciente.celular_formatado = (Pre_Formatacao_Dos_Campos.telefone_formatado(paciente.celular, paciente.codigo_pais_celular))

        if hasattr(paciente, "documento_brasil") and paciente.documento_brasil:
            paciente.cpf_formatado = (Pre_Formatacao_Dos_Campos.cpf_formatado(paciente.documento_brasil.cpf))
        elif hasattr(paciente, "documento_estrangeiro") and paciente.documento_estrangeiro:
            paciente.cpf_formatado = paciente.documento_estrangeiro.documento
        else:
            paciente.cpf_formatado = "Não informado"

        context["historico_agendamentos"] = (paciente.agendamentos.select_related("dentista").order_by("-data", "-horario_inicio"))

        return context

@method_decorator(never_cache, name='dispatch')
class VisualizarFotoTratamentoView(PermissaoUsuarioMixin, View):
    permissao_codename = "view_fototratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get(self, request, pk, *args, **kwargs):
        foto = get_object_or_404(FotoTratamento.objects.select_related('paciente'),pk=pk)

        if not request.user.has_perm('pacientes.view_fototratamento'):
            raise PermissionDenied

        try:
            fernet = Fernet(
                settings.FOTO_ENCRYPTION_KEY.encode()
            )

            foto.foto.open('rb')

            try:
                conteudo_criptografado = foto.foto.read()
            finally:
                foto.foto.close()

            conteudo = fernet.decrypt(conteudo_criptografado)

            with Image.open(io.BytesIO(conteudo)) as imagem:
                formato = imagem.format

            tipos = {
                'JPEG': 'image/jpeg',
                'PNG': 'image/png',
                'WEBP': 'image/webp',
            }

            content_type = tipos.get(formato)

            if not content_type:
                raise PermissionDenied

            response = HttpResponse(
                conteudo,
                content_type=content_type
            )

            response['Content-Disposition'] = 'inline'
            response['Cache-Control'] = 'private, no-store, no-cache, must-revalidate'
            response['Pragma'] = 'no-cache'
            response['X-Content-Type-Options'] = 'nosniff'

            return response

        except InvalidToken:
            raise PermissionDenied
        
class FotoTratamentoListView(PermissaoUsuarioMixin, ListView):
    model = FotoTratamento
    template_name = 'desktop/paciente/imagens/fotos_tratamentos.html'
    context_object_name = 'fotos'

    permissao_codename = "view_fototratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.paciente = get_object_or_404(Paciente, pk=self.kwargs['paciente_id'])

        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return FotoTratamento.objects.filter(paciente=self.paciente).order_by('-criado_em')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.paciente

        return context

class FotoTratamentoUpdateView(PermissaoUsuarioMixin, UpdateView):
    model = FotoTratamento
    template_name = 'desktop/paciente/imagens/form_foto_tratamento.html'
    form_class = FotoTratamentoForm
    context_object_name = 'foto'

    permissao_codename = "change_fototratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return FotoTratamento.objects.filter(paciente_id=self.kwargs['paciente_id'])

    def form_valid(self, form):
        messages.success(self.request, 'Foto do tratamento atualizada com sucesso!')

        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('fotos_tratamentos', kwargs={'paciente_id': self.object.paciente_id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.object.paciente

        return context

class FotoTratamentoCreateView(PermissaoUsuarioMixin, CreateView):
    model = FotoTratamento
    template_name = 'desktop/paciente/imagens/form_foto_tratamento.html'
    form_class = FotoTratamentoForm

    permissao_codename = "add_fototratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.paciente = get_object_or_404(Paciente, pk=self.kwargs['paciente_id'])

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.paciente = self.paciente

        response = super().form_valid(form)
        messages.success(self.request, 'Foto adicionada com sucesso!')

        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.paciente

        return context

    def get_success_url(self):
        return reverse_lazy('fotos_tratamentos', kwargs={'paciente_id': self.paciente.pk})

class FotoTratamentoDeleteView(PermissaoUsuarioMixin, DeleteView):
    model = FotoTratamento
    template_name = 'desktop/paciente/imagens/delete_foto_tratamento.html'
    context_object_name = 'foto'

    permissao_codename = "delete_fototratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        paciente_id = self.object.paciente_id

        self.object.delete()

        messages.success(
            request,
            'Foto excluída com sucesso!'
        )

        return JsonResponse({
            'success': True,
            'redirect_url': reverse(
                'fotos_tratamentos',
                kwargs={'paciente_id': paciente_id}
            )
        })

# orcamento
class ListOrcamentoView(PermissaoUsuarioMixin, ListView):
    model = Orcamento
    template_name = 'desktop/paciente/orcamento/list_orcamentos.html'
    context_object_name = 'orcamentos'
    ordering = ['-data', '-pk']

    permissao_codename = "view_orcamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_paciente(self):
        return get_object_or_404(Paciente, pk=self.kwargs['paciente_pk'])

    def get_queryset(self):
        return (super() .get_queryset() .filter(paciente_id=self.kwargs['paciente_pk']) .select_related('paciente', 'dentista', 'responsavel_orcamento') .prefetch_related('itens') .order_by(*self.ordering))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.get_paciente()
        return context

class OrcamentoDetailView(PermissaoUsuarioMixin, DetailView):
    model = Orcamento
    template_name = 'desktop/paciente/orcamento/detail_orcamento.html'
    context_object_name = 'orcamento'
    pk_url_kwarg = 'orcamento_id'

    permissao_codename = "view_orcamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return Orcamento.objects.select_related('paciente', 'responsavel_orcamento').prefetch_related('itens__tratamento')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['paciente'] = self.object.paciente
        context['itens'] = self.object.itens.all()
        context['titulo'] = 'Visualizar orçamento'

        return context

class OrcamentoCreateView(PermissaoUsuarioMixin, CreateView):
    model = Orcamento
    form_class = OrcamentoForm
    template_name = 'desktop/paciente/orcamento/form_orcamento.html'

    permissao_codename = "add_orcamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.paciente = get_object_or_404(Paciente, pk=kwargs['paciente_id'])

        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy('list_orcamento', kwargs={'paciente_pk': self.paciente.pk})

    def get_initial(self):
        initial = super().get_initial()
        initial.update({'paciente': self.paciente, 'responsavel_orcamento': self.request.user, 'data': timezone.localtime()})

        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)

        form.fields['paciente'].widget = forms.HiddenInput()
        form.fields['responsavel_orcamento'].disabled = True
        form.fields['data'].disabled = True

        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.paciente
        context['tratamentos'] = Tratamento.objects.all().order_by('nome')
        context['regioes'] = ItemOrcamento.DenteRegiao.choices

        if self.request.POST:
            context['formset'] = ItemOrcamentoFormSet(self.request.POST, prefix='itens')

        else:
            context['formset'] = ItemOrcamentoFormSet(prefix='itens')

        context['titulo'] = 'Criar orçamento'

        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']

        if not formset.is_valid():
            return self.form_invalid(form)

        itens_validos = [item for item in formset.cleaned_data if item and not item.get('DELETE', False)]

        if not itens_validos:
            formset._non_form_errors = formset.error_class(['Adicione pelo menos um tratamento ao orçamento.'])

            return self.form_invalid(form)

        with transaction.atomic():
            self.object = form.save(commit=False)
            self.object.paciente = self.paciente
            self.object.responsavel_orcamento = self.request.user
            self.object.data = timezone.now()
            self.object.save()

            formset.instance = self.object
            formset.save()

        messages.success(self.request, 'Orçamento criado com sucesso!')

        return super().form_valid(form)

class OrcamentoDeleteView(PermissaoUsuarioMixin, DeleteView):
    model = Orcamento
    template_name = 'desktop/paciente/orcamento/delete_orcamento.html'
    context_object_name = 'orcamento'
    pk_url_kwarg = 'orcamento_id'

    permissao_codename = "delete_orcamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_orcamento', kwargs={'paciente_pk': self.object.paciente.pk})

    def form_valid(self, form):
        messages.success(
            self.request, 'Orçamento excluído com sucesso!')
        
        return super().form_valid(form)

class DebitosPacienteView(PermissaoUsuarioMixin, ListView):
    model = Debito
    template_name = 'desktop/paciente/debito/list_debito.html'
    context_object_name = 'debitos'

    permissao_codename = "view_debito"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.paciente = get_object_or_404(Paciente, pk=kwargs['paciente_id'])

        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return Debito.objects.filter(paciente=self.paciente).select_related('orcamento').order_by('-criado_em')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        debitos = self.get_queryset()

        context['paciente'] = self.paciente
        context['total_debitos'] = debitos.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
        context['total_pago'] = debitos.filter(status=Debito.Status.PAGO).aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
        context['total_pendente'] = debitos.filter(status=Debito.Status.PENDENTE).aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')

        return context

class DetalheDebitoPacienteView(PermissaoUsuarioMixin, DetailView):
    model = Debito
    template_name = 'desktop/paciente/debito/detalhe.html'
    context_object_name = 'debito'
    pk_url_kwarg = 'debito_id'

    permissao_codename = "view_debito"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return Debito.objects.filter(paciente_id=self.kwargs['paciente_id']).select_related('paciente', 'orcamento').prefetch_related('recebimentos')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.object.paciente

        return context

class GerarDebitoPacienteView(PermissaoUsuarioMixin, View):
    permissao_codename = "add_debito"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    @transaction.atomic
    def post(self, request, paciente_id, orcamento_id):
        paciente = get_object_or_404(Paciente, pk=paciente_id)
        orcamento = get_object_or_404(Orcamento, pk=orcamento_id, paciente=paciente)

        try:
            debito = Debito.gerar_debito(orcamento)

            if debito is None:
                messages.warning(request, 'Este orçamento não possui saldo devedor.')

                return redirect('paciente_debitos', paciente_id=paciente.id)

            messages.success(request, 'Débito gerado com sucesso!')

            return redirect('paciente_detalhe_debito', paciente_id=paciente.id, debito_id=debito.id)

        except Exception as e:
            messages.error(request, f'Não foi possível gerar o débito: {e}')

            return redirect('paciente_debitos', paciente_id=paciente.id)

class QuitarDebitoPacienteView(PermissaoUsuarioMixin, View):
    permissao_codename = "change_debito"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    @transaction.atomic
    def post(self, request, paciente_id, debito_id):
        debito = get_object_or_404(Debito.objects.select_for_update(), pk=debito_id, paciente_id=paciente_id)
        tipo_pagamento = request.POST.get('tipo_pagamento')

        try:
            debito.quitar(tipo_pagamento)
            messages.success(request, 'Débito quitado com sucesso!')

        except ValidationError as e:
            messages.error(request, str(e))

        return redirect('paciente_detalhe_debito', paciente_id=paciente_id, debito_id=debito.id)

class ListaAnamnesesView(PermissaoUsuarioMixin, ListView):
    model = Anamnese
    template_name = 'desktop/paciente/anamnese/lista.html'
    context_object_name = 'anamneses'

    permissao_codename = "view_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.paciente = get_object_or_404(Paciente, pk=kwargs['paciente_id'])

        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return Anamnese.objects.prefetch_related('perguntas')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['paciente'] = self.paciente
        context['preenchimentos'] = (PreenchimentoAnamnese.objects.filter(paciente=self.paciente).select_related('anamnese', 'profissional').order_by('-data_criacao'))

        return context

class IniciarAnamneseView(PermissaoUsuarioMixin, View):
    permissao_codename = "add_preenchimento_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, paciente_id, anamnese_id):
        paciente = get_object_or_404(Paciente, pk=paciente_id)
        anamnese = get_object_or_404(Anamnese, pk=anamnese_id)
        preenchimento = PreenchimentoAnamnese.objects.create(paciente=paciente, anamnese=anamnese, profissional=request.user, origem=PreenchimentoAnamnese.Origem.PROFISSIONAL)

        return redirect('preencher_profissional', codigo=preenchimento.codigo_acesso)

class PreencherProfissionalView(PermissaoUsuarioMixin, FormView):
    permissao_codename = "change_preenchimento_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    template_name = 'desktop/paciente/anamnese/preencher_profissional.html'
    form_class = RespostaAnamneseForm

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied

        self.preenchimento = get_object_or_404(PreenchimentoAnamnese, codigo_acesso=kwargs['codigo'], origem=PreenchimentoAnamnese.Origem.PROFISSIONAL)

        if self.preenchimento.status == 'CON':
            return redirect('detalhes', pk=self.preenchimento.pk)

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['preenchimento'] = self.preenchimento
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['preenchimento'] = self.preenchimento
        context['paciente'] = self.preenchimento.paciente
        return context

    def form_valid(self, form):
        for pergunta in self.preenchimento.anamnese.perguntas.all():
            nome = f'pergunta_{pergunta.id}'
            resposta = form.cleaned_data.get(nome)
            texto = form.cleaned_data.get(f'texto_{pergunta.id}', '')

            RespostaAnamnese.objects.update_or_create(preenchimento=self.preenchimento, pergunta=pergunta, defaults={'resposta': resposta if pergunta.tipo_resposta == 'TX' else None, 'opcao_resposta': resposta if pergunta.tipo_resposta != 'TX' else None, 'texto_complementar': texto})

        self.preenchimento.status = 'CON'
        self.preenchimento.data_conclusao = timezone.now()
        self.preenchimento.save(update_fields=['status', 'data_conclusao'])

        return redirect('sucesso_profissional')

class GerarLinkPacienteView(PermissaoUsuarioMixin, View):
    permissao_codename = "add_preenchimento_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, paciente_id, anamnese_id):
        paciente = get_object_or_404(Paciente, pk=paciente_id)
        anamnese = get_object_or_404(Anamnese, pk=anamnese_id)

        preenchimento = PreenchimentoAnamnese.objects.create(paciente=paciente, anamnese=anamnese, profissional=request.user, origem=PreenchimentoAnamnese.Origem.PACIENTE)
        link = request.build_absolute_uri(reverse('preencher_paciente', kwargs={'codigo': preenchimento.codigo_acesso}))

        return render(request, 'desktop/paciente/anamnese/link_gerado.html', {'link': link, 'paciente': paciente})

class PreencherPacienteView(FormView):
    template_name = 'desktop/paciente/anamnese/preencher_paciente.html'
    form_class = RespostaAnamneseForm

    def dispatch(self, request, *args, **kwargs):
        self.preenchimento = get_object_or_404(PreenchimentoAnamnese, codigo_acesso=kwargs['codigo'], origem=PreenchimentoAnamnese.Origem.PACIENTE, status__in=['PEN', 'AND'])

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['preenchimento'] = self.preenchimento
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['anamnese'] = self.preenchimento.anamnese
        return context

    def form_valid(self, form):
        for pergunta in self.preenchimento.anamnese.perguntas.all():
            nome = f'pergunta_{pergunta.id}'
            resposta = form.cleaned_data.get(nome)
            texto = form.cleaned_data.get(f'texto_{pergunta.id}', '')

            RespostaAnamnese.objects.create(preenchimento=self.preenchimento, pergunta=pergunta, resposta=resposta if pergunta.tipo_resposta == 'TX' else None, opcao_resposta=resposta if pergunta.tipo_resposta != 'TX' else None, texto_complementar=texto)

        self.preenchimento.status = 'CON'
        self.preenchimento.data_conclusao = timezone.now()
        self.preenchimento.save(update_fields=['status', 'data_conclusao'])

        return redirect('sucesso_paciente')

class SucessoProfissionalView(PermissaoUsuarioMixin, View):
    permissao_codename = "add_preenchimento_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get(self, request):
        return render(request, 'desktop/paciente/anamnese/sucesso_profissional.html')

class SucessoPacienteView(View):
    def get(self, request):
        return render(request,'desktop/paciente/anamnese/sucesso_paciente.html')

class DetalhesAnamneseView(PermissaoUsuarioMixin, DetailView):
    model = PreenchimentoAnamnese
    template_name = 'desktop/paciente/anamnese/detalhes.html'
    context_object_name = 'preenchimento'
    
    permissao_codename = "view_preenchimento_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return PreenchimentoAnamnese.objects.select_related('paciente', 'anamnese', 'profissional').prefetch_related('respostas__pergunta')

class DeleteFormularioView(PermissaoUsuarioMixin, DeleteView):
    model = PreenchimentoAnamnese
    template_name = 'desktop/paciente/anamnese/delete.html'
    context_object_name = 'object'
    pk_url_kwarg = 'anamnese_id'

    permissao_codename = "delete_preenchimento_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]
    
    def get_success_url(self):
        return reverse_lazy('lista')

    def form_valid(self, form):
        formularioanamnese = self.object
        mensagem = "Formulario excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

def alertas_atuais(paciente, anamnese):
    ultimo = PreenchimentoAnamnese.objects.filter(paciente=paciente, anamnese=anamnese, status=PreenchimentoAnamnese.Status.CONCLUIDO).order_by('-data_conclusao', '-pk').first()

    if not ultimo:
        return RespostaAnamnese.objects.none()

    respostas = ultimo.respostas.select_related('pergunta')

    return [resposta for resposta in respostas if resposta.gerar_alerta]