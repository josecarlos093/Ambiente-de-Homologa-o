from django.views.generic import View, TemplateView, DetailView, ListView, UpdateView, CreateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from usuarios.utils.pre_formatacao_dos_campos import Pre_Formatacao_Dos_Campos
from django.contrib import messages
from usuarios.utils.permissions import PermissaoUsuarioMixin
from django.db import transaction
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Q
from django.http import JsonResponse
from django.urls import reverse_lazy

from .forms import DadosClinicaForm, CategoriaForm, CadeiraForm, EtiquetaForm, ComoChegouForm, CaixaForm, EspecialidadeForm, TratamentoForm, PlanoForm, AnamneseForm, PerguntaAnamneseForm, ModeloContratoForm
from .models import DadosClinica, Categoria, Cadeira, Etiqueta, ComoChegouPaciente, Caixa, Especialidade, Tratamento, Plano,PlanoTratamento, Anamnese, PerguntaAnamnese, Contrato, ModeloContrato
from pacientes.models import Paciente, Orcamento

# configuração
class ConfiguracaoView(PermissaoUsuarioMixin, TemplateView):
    template_name = 'desktop/configuracao/base_configuracao/base_configuracao.html'

    permissao_codename = "view_dadosclinica"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["total_categorias"] = Categoria.objects.count()
        context["total_cadeiras"] = Cadeira.objects.count()
        context["total_etiquetas"] = Etiqueta.objects.count()
        context["total_origens"] = ComoChegouPaciente.objects.count()
        context["total_caixas"] = Caixa.objects.count()
        context["total_especialidades"] = Especialidade.objects.count()
        context["total_tratamentos"] = Tratamento.objects.count()
        context["total_planos"] = Plano.objects.count()
        context["total_anamneses"] = Anamnese.objects.count()
        context["total_modelo_contrato"] = ModeloContrato.objects.count()
     
        return context

# Dados Da Clinica
class DetailDadosClinicaView(PermissaoUsuarioMixin, DetailView):
    model = DadosClinica
    template_name = 'desktop/configuracao/dados_clinica/dados_clinica.html'
    context_object_name = 'clinica'

    permissao_codename = "view_dadosclinica"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_object(self, queryset=None):
        obj, created = DadosClinica.objects.get_or_create(pk=1)
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        clinica = self.object

        dados_formatados = {
            "cnpj": Pre_Formatacao_Dos_Campos.cnpj_formatado(clinica.cnpj),
            "telefone": Pre_Formatacao_Dos_Campos.telefone_formatado(clinica.telefone),
            "celular": Pre_Formatacao_Dos_Campos.telefone_formatado(clinica.celular),
            "cep": Pre_Formatacao_Dos_Campos.cep_formatado(clinica.cep),
        }

        context["dados_formatados"] = dados_formatados
        return context

class UpdateDadosClinicaView(PermissaoUsuarioMixin, UpdateView):
    model = DadosClinica
    template_name = 'desktop/configuracao/dados_clinica/form_dados_clinica.html'
    form_class = DadosClinicaForm

    permissao_codename = "change_dadosclinica"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('detail_dados_clinica')

    def get_object(self):
        obj, created = DadosClinica.objects.get_or_create(pk=1)
        return obj

    def form_valid(self, form):
        messages.success(self.request, "Dados da clínica atualizados com sucesso.")
        return super().form_valid(form)

# Categorias
class ListCategoriaView(PermissaoUsuarioMixin, ListView):
    model = Categoria
    template_name = 'desktop/configuracao/categoria/list_categoria.html'
    context_object_name = "categorias"

    permissao_codename = "view_categoria"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateCategoriaView(PermissaoUsuarioMixin, CreateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = "desktop/configuracao/categoria/form_categoria.html"

    permissao_codename = "add_categoria"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_categoria')

    def form_valid(self, form):
        categoria = form.save()
        mensagem = "Categoria cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateCategoriaView(PermissaoUsuarioMixin, UpdateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = 'desktop/configuracao/categoria/form_categoria.html'

    permissao_codename = "change_categoria"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_categoria')

    def form_valid(self, form):
        categoria = form.save()
        mensagem = "Categoria atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteCategoriaView(PermissaoUsuarioMixin, DeleteView):
    model = Categoria
    template_name = 'desktop/configuracao/categoria/delete_categoria.html'

    permissao_codename = "delete_categoria"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_categoria')

    def form_valid(self, form):
        categoria = self.object
        mensagem = "Categoria excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

# Cadeiras
class ListCadeiraView(PermissaoUsuarioMixin, ListView):
    model = Cadeira
    template_name = 'desktop/configuracao/cadeira/list_cadeira.html'
    context_object_name = "cadeiras"

    permissao_codename = "view_cadeira"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        status = self.request.GET.get("status", "a")
        queryset = super().get_queryset()

        if status in ["a", "i"]:
            queryset = queryset.filter(status=status)

        return queryset

class CreateCadeiraView(PermissaoUsuarioMixin, CreateView):
    model = Cadeira
    form_class = CadeiraForm
    template_name = 'desktop/configuracao/cadeira/form_cadeira.html'

    permissao_codename = "add_cadeira"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_cadeira')

    def form_valid(self, form):
        cadeira = form.save()
        mensagem = "Cadeira cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateCadeiraView(PermissaoUsuarioMixin, UpdateView):
    model = Cadeira
    form_class = CadeiraForm
    template_name = 'desktop/configuracao/cadeira/form_cadeira.html'

    permissao_codename = "change_cadeira"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_cadeira')

    def form_valid(self, form):
        cadeira = form.save()
        mensagem = "Cadeira atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteCadeiraView(PermissaoUsuarioMixin, DeleteView):
    model = Cadeira
    template_name = 'desktop/configuracao/cadeira/delete_cadeira.html'

    permissao_codename = "delete_cadeira"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_cadeira')

    def form_valid(self, form):
        cadeira = self.object
        mensagem = "Cadeira excluída com sucesso."

        try:
            cadeira.delete()
            messages.success(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": True, "mensagem": mensagem})

            return redirect(self.get_success_url())

        except ValidationError as e:
            mensagem = e.messages[0]
            messages.error(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": False, "fechar_modal": True, "redirecionar": True, "url": self.get_success_url()})

            return redirect(self.get_success_url())

# Etiqueta
class ListEtiquetaView(PermissaoUsuarioMixin, ListView):
    model = Etiqueta
    template_name = 'desktop/configuracao/etiqueta/list_etiqueta.html'
    context_object_name = "etiquetas"

    permissao_codename = "view_etiqueta"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateEtiquetaView(PermissaoUsuarioMixin, CreateView):
    model = Etiqueta
    form_class = EtiquetaForm
    template_name = 'desktop/configuracao/etiqueta/form_etiqueta.html'

    permissao_codename = "add_etiqueta"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_etiqueta')

    def form_valid(self, form):
        etiqueta = form.save()
        mensagem = "Etiqueta cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateEtiquetaView(PermissaoUsuarioMixin, UpdateView):
    model = Etiqueta
    form_class = EtiquetaForm
    template_name = 'desktop/configuracao/etiqueta/form_etiqueta.html'

    permissao_codename = "change_etiqueta"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_etiqueta')

    def form_valid(self, form):
        etiqueta = form.save()
        mensagem = "Etiqueta atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteEtiquetaView(PermissaoUsuarioMixin, DeleteView):
    model = Etiqueta
    template_name = 'desktop/configuracao/etiqueta/delete_etiqueta.html'

    permissao_codename = "delete_etiqueta"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_etiqueta')

    def form_valid(self, form):
        etiqueta = self.object
        mensagem = "Etiqueta excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

# como chegou
class ListComoChegouView(PermissaoUsuarioMixin, ListView):
    model = ComoChegouPaciente
    template_name = 'desktop/configuracao/como_chegou/list_como_chegou.html'
    context_object_name = "comochegoupacientes"
    
    permissao_codename = "view_comochegoupaciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateComoChegouView(PermissaoUsuarioMixin, CreateView):
    model = ComoChegouPaciente
    form_class = ComoChegouForm
    template_name = 'desktop/configuracao/como_chegou/form_como_chegou.html'

    permissao_codename = "add_comochegoupaciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_como_chegou')

    def form_valid(self, form):
        como_chegou = form.save()
        mensagem = "Origem cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateComoChegouView(PermissaoUsuarioMixin, UpdateView):
    model = ComoChegouPaciente
    form_class = ComoChegouForm
    template_name = 'desktop/configuracao/como_chegou/form_como_chegou.html'

    permissao_codename = "change_comochegoupaciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
            return reverse_lazy('list_como_chegou')

    def form_valid(self, form):
        form.save()
        mensagem = "Origem atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {campo: [str(m) for m in msgs] for campo, msgs in form.errors.items()}
            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteComoChegouView(PermissaoUsuarioMixin, DeleteView):
    model = ComoChegouPaciente
    template_name = 'desktop/configuracao/como_chegou/delete_como_chegou.html'

    permissao_codename = "delete_comochegoupaciente"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_como_chegou')

    def form_valid(self, form):
        comochegou = self.object
        mensagem = "Origem excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

# Caixa
class ListCaixaView(PermissaoUsuarioMixin, ListView):
    model = Caixa
    template_name = 'desktop/configuracao/caixa/list_caixa.html'
    context_object_name = "caixas"

    permissao_codename = "view_caixa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        status = self.request.GET.get("status", "a")
        queryset = super().get_queryset()

        if status in ["a", "i"]:
            queryset = queryset.filter(status=status)

        return queryset

class CreateCaixaView(PermissaoUsuarioMixin, CreateView):
    model = Caixa
    form_class = CaixaForm
    template_name = 'desktop/configuracao/caixa/form_caixa.html'

    permissao_codename = "add_caixa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_caixa')

    def form_valid(self, form):
        caixa = form.save()
        mensagem = "Caixa cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateCaixaView(PermissaoUsuarioMixin, UpdateView):
    model = Caixa
    form_class = CaixaForm
    template_name = 'desktop/configuracao/caixa/form_caixa.html'

    permissao_codename = "change_caixa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_caixa')

    def form_valid(self, form):
        caixa = form.save()
        mensagem = "Caixa atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteCaixaView(PermissaoUsuarioMixin, DeleteView):
    model = Caixa
    template_name = 'desktop/configuracao/caixa/delete_caixa.html'

    permissao_codename = "delete_caixa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_caixa')

    def form_valid(self, form):
        caixa = self.object
        mensagem = "Caixa excluída com sucesso."

        try:
            caixa.delete()
            messages.success(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": True, "mensagem": mensagem})

            return redirect(self.get_success_url())

        except ValidationError as e:
            mensagem = e.messages[0]
            messages.error(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": False, "fechar_modal": True, "redirecionar": True, "url": self.get_success_url()})

            return redirect(self.get_success_url())

# Especialidade
class ListEspecialidadeView(PermissaoUsuarioMixin, ListView):
    model = Especialidade
    template_name = 'desktop/configuracao/especialidade/list_especialidade.html'
    context_object_name = "especialidades"

    permissao_codename = "view_especialidade"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]
    
class CreateEspecialidadeView(PermissaoUsuarioMixin, CreateView):
    model = Especialidade
    form_class = EspecialidadeForm
    template_name = "desktop/configuracao/especialidade/form_especialidade.html"

    permissao_codename = "add_especialidade"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_especialidade')

    def form_valid(self, form):
        especialidade = form.save()
        mensagem = "Especialidade cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateEspecialidadeView(PermissaoUsuarioMixin, UpdateView):
    model = Especialidade
    form_class = EspecialidadeForm
    template_name = 'desktop/configuracao/especialidade/form_especialidade.html'

    permissao_codename = "change_especialidade"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_especialidade')

    def form_valid(self, form):
        especialidade = form.save()
        mensagem = "Especialidade atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteEspecialidadeView(PermissaoUsuarioMixin, DeleteView):
    model = Especialidade
    template_name = 'desktop/configuracao/especialidade/delete_especialidade.html'

    permissao_codename = "delete_especialidade"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_especialidade')

    def form_valid(self, form):
        especialidade = self.object
        mensagem = "Especialidade excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

# Tratamento
class DetailTratamentoView(PermissaoUsuarioMixin, DetailView):
    model = Tratamento
    template_name = 'desktop/configuracao/tratamento/detail_tratamento.html'
    context_object_name = 'tratamento'

    permissao_codename = "view_tratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class ListTratamentoView(PermissaoUsuarioMixin, ListView):
    model = Tratamento
    template_name = 'desktop/configuracao/tratamento/list_tratamento.html'
    context_object_name = 'tratamentos'

    permissao_codename = "view_tratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]
    
    def get_queryset(self):
        queryset = (
            Tratamento.objects
            .prefetch_related('especialidades')
            .order_by('nome')
        )

        pesquisa = self.request.GET.get('pesquisa', '').strip()
        especialidade = self.request.GET.get('especialidade', '')
        ativo = self.request.GET.get('ativo', '')

        # Pesquisa por nome do tratamento
        # ou nome da especialidade
        if pesquisa:
            queryset = queryset.filter(
                Q(nome__icontains=pesquisa)
            )

        # Filtro por especialidade
        if especialidade:
            queryset = queryset.filter(
                especialidades__id=especialidade
            )

        # Filtro por ativo/inativo
        if ativo in ['true', 'false']:
            queryset = queryset.filter(
                ativo=(ativo == 'true')
            )

        return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['especialidades'] = (
            Especialidade.objects
            .order_by('nome')
        )

        context['filtros'] = {
            'pesquisa': self.request.GET.get('pesquisa', ''),
            'especialidade': self.request.GET.get('especialidade', ''),
            'ativo': self.request.GET.get('ativo', ''),
        }

        return context

class CreateTratamentoView(PermissaoUsuarioMixin, CreateView):
    model = Tratamento
    template_name = 'desktop/configuracao/tratamento/form_tratamento.html'
    form_class = TratamentoForm

    permissao_codename = "add_tratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_tratamento')

    def form_valid(self, form):
        tratamento = form.save()
        mensagem = "Tratamento cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateTratamentoView(PermissaoUsuarioMixin, UpdateView):
    model = Tratamento
    template_name = 'desktop/configuracao/tratamento/form_tratamento.html'
    form_class = TratamentoForm

    permissao_codename = "change_tratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_tratamento')

    def form_valid(self, form):
        tratamento = form.save()
        mensagem = "Tratamento atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteTratamentoView(PermissaoUsuarioMixin, DeleteView):
    model = Tratamento
    template_name = 'desktop/configuracao/tratamento/delete_tratamento.html'
    
    permissao_codename = "delete_tratamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_tratamento')

    def form_valid(self, form):
        tratamento = self.object
        mensagem = "Tratamento excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

# Plano
class DetailPlanoView(PermissaoUsuarioMixin, DetailView):
    model = Plano
    template_name = "desktop/configuracao/plano/detail_plano.html"
    context_object_name = "plano"

    permissao_codename = "view_plano"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["especialidades"] = Especialidade.objects.all().order_by("nome")
        context["tratamentos"] = (PlanoTratamento.objects.filter(plano=self.object, ativo=True) .select_related("tratamento").prefetch_related("tratamento__especialidades"))

        return context

class ListPlanoView(PermissaoUsuarioMixin, ListView):
    model = Plano
    template_name = "desktop/configuracao/plano/list_plano.html"
    context_object_name = "planos"

    permissao_codename = "view_plano"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return (Plano.objects.prefetch_related("plano_tratamentos__tratamento").order_by("nome"))

class CreatePlanoView(PermissaoUsuarioMixin, CreateView):
    model = Plano
    template_name = "desktop/configuracao/plano/form_plano.html"
    form_class = PlanoForm

    permissao_codename = "add_plano"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["especialidades"] = Especialidade.objects.all().order_by("nome")
        context["tratamentos"] = Tratamento.objects.filter(ativo=True).prefetch_related("especialidades")

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                self.object = form.save()

                tratamentos_ids = set(map(int, self.request.POST.getlist("tratamentos")))
                todos_tratamentos = Tratamento.objects.filter(ativo=True)
                registros = [PlanoTratamento(plano=self.object, tratamento=tratamento, ativo=(tratamento.id in tratamentos_ids))for tratamento in todos_tratamentos]

                PlanoTratamento.objects.bulk_create(registros)

            mensagem = "Plano adicionado com sucesso."
            messages.success(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": True, "mensagem": mensagem, "redirect": str(self.get_success_url())})

            return redirect(self.get_success_url())

        except Exception as e:
            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": False, "erros": {"__all__": [str(e)]}}, status=400)

            raise

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

    def get_success_url(self):
        return reverse_lazy('list_plano')

class UpdatePlanoView(PermissaoUsuarioMixin, UpdateView):
    model = Plano
    template_name = "desktop/configuracao/plano/form_plano.html"
    form_class = PlanoForm

    permissao_codename = "change_plano"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["especialidades"] = Especialidade.objects.all().order_by("nome")
        context["tratamentos"] = Tratamento.objects.filter(ativo=True).prefetch_related("especialidades")
        context["selecionados"] = list(PlanoTratamento.objects.filter(plano=self.object, ativo=True).values_list("tratamento_id", flat=True))

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                self.object = form.save()

                tratamentos_ids = set(map(int, self.request.POST.getlist("tratamentos")))
                todos_tratamentos = Tratamento.objects.filter(ativo=True)

                for tratamento in todos_tratamentos:
                    esta_marcado = tratamento.id in tratamentos_ids

                    PlanoTratamento.objects.update_or_create(plano=self.object, tratamento=tratamento, defaults={"ativo": esta_marcado})

            mensagem = "Plano atualizado com sucesso."
            messages.success(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": True, "mensagem": mensagem, "redirect": str(self.get_success_url())})

            return redirect(self.get_success_url())

        except Exception as e:
            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": False, "erros": {"__all__": [str(e)]}}, status=400)

            raise

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

    def get_success_url(self):
        return reverse_lazy('list_plano')

class DeletePlanoView(PermissaoUsuarioMixin, DeleteView):
    model = Plano
    template_name = "desktop/configuracao/plano/delete_plano.html"
    
    permissao_codename = "delete_plano"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_plano')

    def form_valid(self, form):
        plano = self.object
        mensagem = "Plano excluído com sucesso."

        try:
            plano.delete()
            messages.success(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": True, "mensagem": mensagem})

            return redirect(self.get_success_url())

        except ValidationError as e:
            mensagem = e.messages[0]
            messages.error(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": False, "fechar_modal": True, "redirecionar": True, "url": self.get_success_url()})

            return redirect(self.get_success_url())

# Anamnese
class DetailAnamneseView(PermissaoUsuarioMixin, DetailView):
    model = Anamnese
    template_name = "desktop/configuracao/anamnese/base_anamnese/detail_anamnese.html"
    context_object_name = "anamnese"

    permissao_codename = "view_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["perguntas"] = self.object.perguntas.all().order_by("pergunta")

        return context

class ListAnamneseView(PermissaoUsuarioMixin, ListView):
    model = Anamnese
    context_object_name = 'anamneses'
    template_name = 'desktop/configuracao/anamnese/base_anamnese/list_anamnese.html'

    permissao_codename = "view_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateAnamneseView(PermissaoUsuarioMixin, CreateView):
    model = Anamnese
    template_name = "desktop/configuracao/anamnese/base_anamnese/form_anamnese.html"
    form_class = AnamneseForm

    permissao_codename = "add_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["perguntas"] = PerguntaAnamnese.objects.all().order_by("pergunta")
        return context

    def get_success_url(self):
        return reverse_lazy("list_especialidade")

    def form_valid(self, form):
        self.object = form.save()

        perguntas = self.request.POST.getlist("perguntas")
        self.object.perguntas.set(perguntas)

        mensagem = "Anamnese adicionada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)


class UpdateAnamneseView(PermissaoUsuarioMixin, UpdateView):
    model = Anamnese
    template_name = "desktop/configuracao/anamnese/base_anamnese/form_anamnese.html"
    form_class = AnamneseForm

    permissao_codename = "change_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["perguntas"] = PerguntaAnamnese.objects.all().order_by("pergunta")
        context["perguntas_selecionadas"] = set(self.object.perguntas.values_list("id", flat=True))

        return context

    def get_success_url(self):
        return reverse_lazy("list_especialidade")

    def form_valid(self, form):
        self.object = form.save()

        perguntas = self.request.POST.getlist("perguntas")
        self.object.perguntas.set(perguntas)

        mensagem = "Anamnese atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteAnamneseView(PermissaoUsuarioMixin, DeleteView):
    model = Anamnese
    template_name = 'desktop/configuracao/anamnese/base_anamnese/delete_anamnese.html'
    permissao_codename = "delete_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_anamnese')

    def form_valid(self, form):
        anamnese = self.object
        mensagem = "Anamnese excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

# Pergunta
class ListPerguntaAnamneseView(PermissaoUsuarioMixin, ListView):
    model = PerguntaAnamnese
    context_object_name = "perguntas"
    template_name = "desktop/configuracao/anamnese/pergunta_anamnese/list_pergunta_anamnese.html"
    permissao_codename = "view_perguntaanamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return PerguntaAnamnese.objects.all().order_by("pergunta")

class CreatePerguntaAnamneseView(PermissaoUsuarioMixin, CreateView):
    model = PerguntaAnamnese
    template_name = "desktop/configuracao/anamnese/pergunta_anamnese/form_pergunta_anamnese.html"
    form_class = PerguntaAnamneseForm
    permissao_codename = "add_perguntaanamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_pergunta_anamnese')

    def form_valid(self, form):
        perguntaanamnese = form.save()
        mensagem = "Pergunta cadastrada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdatePerguntaAnamneseView(PermissaoUsuarioMixin, UpdateView):
    model = PerguntaAnamnese
    template_name = "desktop/configuracao/anamnese/pergunta_anamnese/form_pergunta_anamnese.html"
    form_class = PerguntaAnamneseForm
    permissao_codename = "change_perguntaanamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_pergunta_anamnese')

    def form_valid(self, form):
        perguntaanamnese = form.save()
        mensagem = "Pergunta atualizada com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeletePerguntaAnamneseView(PermissaoUsuarioMixin, DeleteView):
    model = PerguntaAnamnese
    template_name = "desktop/configuracao/anamnese/pergunta_anamnese/delete_pergunta_anamnese.html"
    permissao_codename = "delete_perguntaanamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_especialidade')

    def form_valid(self, form):
        perguntaanamnese = self.object
        mensagem = "Pergunta excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

class AlternarPerguntaAnamneseView(PermissaoUsuarioMixin, View):
    permissao_codename = "change_anamnese"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, pk, pergunta_id):
        anamnese = get_object_or_404(Anamnese, pk=pk)
        pergunta = get_object_or_404(PerguntaAnamnese, pk=pergunta_id)

        if anamnese.perguntas.filter(pk=pergunta.pk).exists():
            anamnese.perguntas.remove(pergunta)
            messages.success(request, "Pergunta desativada.")
        else:
            anamnese.perguntas.add(pergunta)
            messages.success(request, "Pergunta ativada.")

        return redirect("listar_pergunta_anamnese", pk=anamnese.pk)

class ListModeloContratoView(PermissaoUsuarioMixin, ListView):
    model = ModeloContrato
    template_name = 'desktop/configuracao/contrato/list_contrato.html'
    context_object_name = 'contratos'
    ordering = ['-criado_em']

    permissao_codename = "view_modelocontrato"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateModeloContratoView(PermissaoUsuarioMixin, CreateView):
    model = ModeloContrato
    form_class = ModeloContratoForm
    template_name = 'desktop/configuracao/contrato/form_contrato.html'
    success_url = reverse_lazy('list_contrato')

    permissao_codename = "add_modelocontrato"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        messages.success(self.request, 'Modelo do contrato cadastrado com sucesso!')
        
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Não foi possível cadastrar o modelo. Verifique os campos.')

        return super().form_invalid(form)
    
class UpdateModeloContratoView(PermissaoUsuarioMixin, UpdateView):
    model = ModeloContrato
    form_class = ModeloContratoForm
    template_name = 'desktop/configuracao/contrato/form_contrato.html'
    success_url = reverse_lazy('list_contrato')

    permissao_codename = "change_modelocontrato"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class DeleteModeloContratoView(PermissaoUsuarioMixin, DeleteView):
    model = ModeloContrato
    template_name = 'desktop/configuracao/contrato/delete_contrato.html'

    permissao_codename = "delete_modelocontrato"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_contrato')

    def form_valid(self, form):
        caixa = self.object
        mensagem = "Modelo Contrato excluída com sucesso."

        try:
            caixa.delete()
            messages.success(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": True, "mensagem": mensagem})

            return redirect(self.get_success_url())

        except ValidationError as e:
            mensagem = e.messages[0]
            messages.error(self.request, mensagem)

            if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"sucesso": False, "fechar_modal": True, "redirecionar": True, "url": self.get_success_url()})

            return redirect(self.get_success_url())

@transaction.atomic
def gerar_contrato(request, pk):
    paciente = get_object_or_404(Paciente, pk=pk)

    if request.method != 'POST':
        return redirect(request.META.get('HTTP_REFERER', '/'))

    orcamento = get_object_or_404(Orcamento, pk=request.POST.get('orcamento'), paciente=paciente)
    contrato = Contrato.objects.filter(orcamento=orcamento).first()

    if contrato:
        messages.warning(request, 'Este orçamento já possui um contrato.')

        return redirect('detail_contrato', pk=contrato.pk)

    modelo = ModeloContrato.objects.filter(padrao=True).first()

    if not modelo:
        messages.error(request, 'Nenhum modelo padrão de contrato cadastrado.')

        return redirect(request.META.get('HTTP_REFERER', '/'))

    contrato = Contrato(modelo=modelo, paciente=paciente, orcamento=orcamento)
    contrato.save()
    messages.success(request, 'Contrato gerado com sucesso!')

    return redirect('detail_contrato', pk=contrato.pk)

class DetailContratoView(PermissaoUsuarioMixin, View):
    template_name = 'desktop/configuracao/contrato/detail_contrato.html'

    permissao_codename = "view_contrato"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get(self, request, pk):
        contrato = get_object_or_404(Contrato.objects.select_related('paciente', 'orcamento', 'modelo'), pk=pk)
        context = {'contrato': contrato}

        return render(request, self.template_name, context)