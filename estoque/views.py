from django.views.generic import (View, ListView, DetailView, CreateView, UpdateView, DeleteView)
from django.contrib import messages
import openpyxl
from usuarios.utils.permissions import PermissaoUsuarioMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.http import JsonResponse, HttpResponse
from django.db.models import F

from .models import ProdutoEstoque, RetiradaEstoque
from .forms import ProdutoEstoqueForm, RetiradaEstoqueForm

class DetailProdutoView(PermissaoUsuarioMixin, DetailView):
    model = ProdutoEstoque
    template_name = "desktop/estoque/detail_produto.html"
    context_object_name = "produto"

    # Estoque | Produto do estoque
    permissao_codename = "view_produtoestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class ListEstoqueView(PermissaoUsuarioMixin, ListView):
    model = ProdutoEstoque
    template_name = "desktop/estoque/list_estoque.html"
    context_object_name = "produtos"
    ordering = ["nome"]

    permissao_codename = "view_produtoestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get("q", "").strip()

        if q:
            queryset = queryset.filter(nome__icontains=q)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        estoque_baixo = ProdutoEstoque.objects.filter(quantidade_atual__lt=F("quantidade_ideal")).order_by("nome")
        context["estoque_baixo"] = estoque_baixo
        context["total_estoque_baixo"] = estoque_baixo.count()
        return context

class ListRetiradasProdutoView(PermissaoUsuarioMixin, ListView):
    model = RetiradaEstoque
    template_name = "desktop/estoque/list_retiradas_produto.html"
    context_object_name = "retiradas"

    permissao_codename = "view_retiradaestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return (RetiradaEstoque.objects.select_related("produto", "retirado_por", "autorizado_por").order_by("-data_retirada"))

class CreateProdutoView(PermissaoUsuarioMixin, CreateView):
    model = ProdutoEstoque
    form_class = ProdutoEstoqueForm
    template_name = "desktop/estoque/form_produto.html"
    success_url = reverse_lazy("estoque")

    permissao_codename = "add_produtoestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        produto = form.save()
        mensagem = "Produto cadastrado com sucesso."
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

class UpdateProdutoView(PermissaoUsuarioMixin, UpdateView):
    model = ProdutoEstoque
    form_class = ProdutoEstoqueForm
    template_name = "desktop/estoque/form_produto.html"
    success_url = reverse_lazy("estoque")

    permissao_codename = "change_produtoestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        produto = form.save()
        mensagem = "Produto atualizado com sucesso."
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

class DeleteProdutoView(PermissaoUsuarioMixin, DeleteView):
    model = ProdutoEstoque
    template_name = "desktop/estoque/delete_produto.html"
    success_url = reverse_lazy("estoque")

    permissao_codename = "delete_produtoestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        produto = self.object
        mensagem = "Produto excluído com sucesso."

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            produto.delete()
            messages.success(self.request, mensagem)
            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        messages.success(self.request, mensagem)
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class CreateRetirarEstoqueView(PermissaoUsuarioMixin, CreateView):
    model = RetiradaEstoque
    form_class = RetiradaEstoqueForm
    template_name = "desktop/estoque/create_retirar_estoque.html"

    permissao_codename = "add_retiradaestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.produto = get_object_or_404(ProdutoEstoque, pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["produto"] = self.produto
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["produto"] = self.produto
        kwargs["usuario"] = self.request.user
        return kwargs

    def form_valid(self, form):
        self.object = form.save()
        mensagem = "Retirada realizada com sucesso."
        messages.success(self.request, mensagem, extra_tags="retirada")

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem, "redirect_url": self.get_success_url()})

        return redirect(self.get_success_url())

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

    def get_success_url(self):
        return reverse_lazy("detail_produto", kwargs={"pk": self.produto.pk})

class ExportarEstoqueExcelView(PermissaoUsuarioMixin, View):
    permissao_codename = "view_produtoestoque"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get(self, request):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Relatório de Estoque"

        cabecalho = ['PRODUTO', 'QUANTIDADE', 'QTD IDEAL', 'NÍVEL CRÍTICO']
        ws.append(cabecalho)

        for produto in ProdutoEstoque.objects.all().order_by('nome'):
            nivel_critico = "Sim" if produto.quantidade_atual < produto.quantidade_ideal else "Não"

            ws.append([
                produto.nome.upper(),
                produto.quantidade_atual,
                produto.quantidade_ideal,
                nivel_critico
            ])

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="Clinica Sorriso & Cia.xlsx"'

        wb.save(response)
        return response