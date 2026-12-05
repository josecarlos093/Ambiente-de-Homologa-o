import calendar
from django.views.generic import DetailView, ListView, CreateView, UpdateView, DeleteView
from datetime import date, timedelta
from django.db.models.functions import Coalesce
from django.contrib import messages
from django.http import JsonResponse
from usuarios.utils.permissions import PermissaoUsuarioMixin
from django.urls import reverse_lazy
from decimal import Decimal
from django.utils import timezone
from django.db.models import DecimalField, Q, Sum, Value

from .forms import DespesaForm, ReceitaSemVinculoForm
from pacientes.models import Recebimento
from .models import Despesa, ReceitaSemVinculo, MeioPagamento, TipoRepeticao, Caixa, Categoria, normalizar_texto_busca

def parse_data(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None

def total_valor(queryset):
    resultado = queryset.aggregate(
        total=Coalesce(
            Sum('valor'),
            Value(Decimal('0.00')),
            output_field=DecimalField(
                max_digits=12,
                decimal_places=2
            )
        )
    )

    return resultado['total']

def get_periodo_datas(periodo, data_inicio=None, data_fim=None):
    hoje = timezone.localdate()

    if periodo == 'semana':
        inicio = hoje - timedelta(days=hoje.weekday())
        fim = inicio + timedelta(days=6)
    elif periodo == 'mes':
        inicio = hoje.replace(day=1)
        ultimo_dia = calendar.monthrange(hoje.year, hoje.month)[1]
        fim = hoje.replace(day=ultimo_dia)
    elif periodo == 'mes_passado':
        primeiro_dia_mes_atual = hoje.replace(day=1)
        fim = primeiro_dia_mes_atual - timedelta(days=1)
        inicio = fim.replace(day=1)
    elif periodo == 'ultimos_30_dias':
        fim = hoje
        inicio = hoje - timedelta(days=29)
    elif periodo == 'ano':
        inicio = hoje.replace(month=1, day=1)
        fim = hoje.replace(month=12, day=31)
    elif periodo == 'personalizado':
        inicio = data_inicio or hoje
        fim = data_fim or hoje
    elif periodo == 'todos':
        return None, None
    else:
        inicio = fim = hoje

    return inicio, fim

def somar_meses(data_base, meses):
    mes = data_base.month - 1 + meses
    ano = data_base.year + mes // 12
    mes = mes % 12 + 1
    dia = min(data_base.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia)

def somar_anos(data_base, anos):
    ano = data_base.year + anos
    dia = min(data_base.day, calendar.monthrange(ano, data_base.month)[1])
    return date(ano, data_base.month, dia)

def somar_intervalo(data_base, tipo_repeticao, quantidade):

    if tipo_repeticao == TipoRepeticao.SEMANAL:
        return data_base + timedelta(weeks=quantidade)

    if tipo_repeticao == TipoRepeticao.QUINZENAL:
        return data_base + timedelta(days=15 * quantidade)

    if tipo_repeticao == TipoRepeticao.MENSAL:
        return somar_meses(data_base, quantidade)

    if tipo_repeticao == TipoRepeticao.ANUAL:
        return somar_anos(data_base, quantidade)

    return data_base

def get_filtros_financeiro(request):

    periodo = request.GET.get('periodo', 'todos')
    q = request.GET.get('q', '').strip()

    data_inicio = request.GET.get('data_inicio', '')
    data_fim = request.GET.get('data_fim', '')

    tipos = request.GET.getlist('tipo')
    status_list = request.GET.getlist('status')

    meio_pagamento = request.GET.get('meio_pagamento', '')
    caixa_id = request.GET.get('caixa', '')
    categoria_id = request.GET.get('categoria', '')

    inicio, fim = get_periodo_datas(
        periodo,
        parse_data(data_inicio),
        parse_data(data_fim)
    )

    despesas = Despesa.objects.select_related(
        'categoria',
        'caixa'
    )

    receitas = ReceitaSemVinculo.objects.all()

    recebimentos = Recebimento.objects.select_related(
        'debito',
        'debito__paciente',
        'debito__orcamento'
    )

    # FILTRO DE DATA
    if inicio and fim:

        despesas = despesas.filter(
            data_vencimento__range=(inicio, fim)
        )

        receitas = receitas.filter(
            data_vencimento__range=(inicio, fim)
        )

        recebimentos = recebimentos.filter(
            data_recebimento__date__range=(inicio, fim)
        )

    # FILTRO DE DESCRIÇÃO
    if q:

        termo_busca = normalizar_texto_busca(q)

        despesas = despesas.filter(
            descricao_busca__contains=termo_busca
        )

        receitas = receitas.filter(
            descricao_busca__contains=termo_busca
        )

        # Temporariamente desativado porque o nome
        # do paciente também é um campo criptografado.
        recebimentos = recebimentos.none()

    # FILTRO DE TIPO
    if tipos:

        if 'despesa' not in tipos:
            despesas = despesas.none()

        if 'receita' not in tipos:
            receitas = receitas.none()
            recebimentos = recebimentos.none()

    # FILTRO DE STATUS
    if status_list:

        hoje = timezone.localdate()

        despesas_q = Q()
        receitas_q = Q()

        if 'pagas' in status_list:
            despesas_q |= Q(pago=True)
            receitas_q |= Q(pago=True)

        if 'nao_pagas' in status_list:
            despesas_q |= Q(pago=False)
            receitas_q |= Q(pago=False)

        if 'agendadas' in status_list:
            despesas_q |= Q(
                pago=False,
                data_vencimento__gte=hoje
            )

            receitas_q |= Q(
                pago=False,
                data_vencimento__gte=hoje
            )

        if 'em_atraso' in status_list:
            despesas_q |= Q(
                pago=False,
                data_vencimento__lt=hoje
            )

            receitas_q |= Q(
                pago=False,
                data_vencimento__lt=hoje
            )

        despesas = despesas.filter(despesas_q)
        receitas = receitas.filter(receitas_q)

        # Recebimentos dos pacientes já são recebimentos realizados.
        if 'nao_pagas' in status_list or 'agendadas' in status_list or 'em_atraso' in status_list:
            if 'pagas' not in status_list:
                recebimentos = recebimentos.none()

    # FILTRO DE MEIO DE PAGAMENTO
    if meio_pagamento:

        despesas = despesas.filter(
            meio_pagamento=meio_pagamento
        )

        # Receita sem vínculo não possui meio de pagamento.
        receitas = receitas.none()

        recebimentos = recebimentos.filter(
            tipo_pagamento=meio_pagamento.upper()
        )

    # FILTRO DE CAIXA
    if caixa_id:

        despesas = despesas.filter(
            caixa_id=caixa_id
        )

        # Os outros dois models não possuem caixa.
        receitas = receitas.none()
        recebimentos = recebimentos.none()

    # FILTRO DE CATEGORIA
    if categoria_id:

        despesas = despesas.filter(
            categoria_id=categoria_id
        )

    filtros = {
        'periodo': periodo,
        'q': q,
        'data_inicio': data_inicio,
        'data_fim': data_fim,
        'tipos': tipos,
        'status_list': status_list,
        'meio_pagamento': meio_pagamento,
        'caixa_id': caixa_id,
        'categoria_id': categoria_id,
    }

    return despesas, receitas, recebimentos, filtros

class FinanceiroView(PermissaoUsuarioMixin, ListView):
    template_name = 'desktop/financeiro/financeiro.html'
    context_object_name = 'lancamentos'
    paginate_by = 20

    permissao_codename = "view_despesa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        despesas, receitas, recebimentos, filtros = (get_filtros_financeiro(self.request))
        lancamentos = []

        # DESPESAS
        for despesa in despesas:

            lancamentos.append({
                'tipo': 'despesa',
                'descricao': despesa.descricao,
                'valor': despesa.valor,
                'data': (
                    despesa.data_pagamento
                    if despesa.pago and despesa.data_pagamento
                    else despesa.data_vencimento
                ),
                'pago': despesa.pago,
                'objeto': despesa,
            })

        # RECEITAS SEM VÍNCULO
        for receita in receitas:

            lancamentos.append({
                'tipo': 'receita',
                'descricao': receita.descricao,
                'valor': receita.valor,
                'data': (
                    receita.data_pagamento
                    if receita.pago and receita.data_pagamento
                    else receita.data_vencimento
                ),
                'pago': receita.pago,
                'objeto': receita,
            })

        # RECEITAS PELO ORÇAMENTO
        for recebimento in recebimentos:

            lancamentos.append({
                'tipo': 'receita',
                'descricao': (
                    f'Recebimento - '
                    f'{recebimento.debito.paciente.nome}'
                ),
                'valor': recebimento.valor,
                'data': recebimento.data_recebimento.date(),
                'pago': True,
                'objeto': recebimento,
                'somente_visualizacao': True,
            })

        return sorted(
            lancamentos,
            key=lambda item: item['data'],
            reverse=True
        )

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        despesas, receitas, recebimentos, filtros = (
            get_filtros_financeiro(self.request)
        )

        # RECEITAS
        total_receitas_recebidas = (
            total_valor(receitas.filter(pago=True))
            + total_valor(recebimentos)
        )

        total_receitas_a_receber = total_valor(
            receitas.filter(pago=False)
        )

        # DESPESAS PAGAS
        total_despesas_pagas = total_valor(
            despesas.filter(pago=True).values('valor_pago')
        ) if False else despesas.filter(
            pago=True
        ).aggregate(
            total=Coalesce(
                Sum('valor'),
                Value(Decimal('0.00')),
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2
                )
            )
        )['total']

        # DESPESAS A PAGAR
        total_despesas_a_pagar = total_valor(
            despesas.filter(pago=False)
        )

        context.update(filtros)

        context.update({
            'tab_ativa': 'fluxo_caixa',
            'total_receitas_recebidas': total_receitas_recebidas,
            'total_receitas_a_receber': total_receitas_a_receber,
            'total_receitas_previsto': (total_receitas_recebidas + total_receitas_a_receber),
            'total_despesas_pagas': total_despesas_pagas,
            'total_despesas_a_pagar': total_despesas_a_pagar,
            'total_despesas_previsto': (total_despesas_pagas + total_despesas_a_pagar),
            'saldo': (total_receitas_recebidas - total_despesas_pagas),
            'saldo_previsto': (total_receitas_recebidas + total_receitas_a_receber - total_despesas_pagas - total_despesas_a_pagar),
            'caixas': Caixa.objects.all(),
            'categorias': Categoria.objects.all(),
            'meios_pagamento': MeioPagamento.choices,
        })

        return context

class DetailDespesaView(PermissaoUsuarioMixin, DetailView):
    model = Despesa
    template_name = 'desktop/financeiro/despesa/detail_despesa.html'
    context_object_name = 'despesa'
    pk_url_kwarg = 'pk'

    permissao_codename = "view_despesa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateDespesaView(PermissaoUsuarioMixin, CreateView):
    model = Despesa
    form_class = DespesaForm
    template_name = 'desktop/financeiro/despesa/form_despesa.html'

    permissao_codename = "add_despesa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_financeiro')

    def form_valid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            despesa = form.save()
            mensagem = "Despesa cadastrada com sucesso."
            messages.success(self.request, mensagem)

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        messages.success(self.request, "Despesa cadastrada com sucesso.")

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateDespesaView(PermissaoUsuarioMixin, UpdateView):
    model = Despesa
    form_class = DespesaForm
    template_name = 'desktop/financeiro/despesa/form_despesa.html'
    pk_url_kwarg = 'pk'

    permissao_codename = "change_despesa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_financeiro')

    def form_valid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            despesa = form.save()
            mensagem = "Despesa atualizada com sucesso."
            messages.success(self.request, mensagem)

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        messages.success(self.request, "Despesa atualizada com sucesso.")

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteDespesaView(PermissaoUsuarioMixin, DeleteView):
    model = Despesa
    template_name = 'desktop/financeiro/despesa/delete_despesa.html'
    permissao_codename = "delete_despesa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    permissao_codename = "delete_despesa"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_financeiro')

    def form_valid(self, form):
        despesa = self.object
        mensagem = "Despesa excluída com sucesso."
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        return super().form_valid(form)

class DetailReceitaSemVinculoView(PermissaoUsuarioMixin, DetailView):
    model = ReceitaSemVinculo
    template_name = 'desktop/financeiro/receita_sem_vinculo/detail_receita_sem_vinculo.html'
    context_object_name = 'receita'
    pk_url_kwarg = 'pk'

    permissao_codename = "view_receitasemvinculo"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

class CreateReceitaSemVinculoView(PermissaoUsuarioMixin, CreateView):
    model = ReceitaSemVinculo
    form_class = ReceitaSemVinculoForm
    template_name = 'desktop/financeiro/receita_sem_vinculo/form_receita_sem_vinculo.html'

    permissao_codename = "add_receitasemvinculo"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_financeiro')

    def form_valid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            receita = form.save()

            mensagem = "Receita sem vínculo cadastrada com sucesso."
            messages.success(self.request, mensagem)

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        messages.success(self.request, "Receita sem vínculo cadastrada com sucesso.")

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class UpdateReceitaSemVinculoView(PermissaoUsuarioMixin, UpdateView):
    model = ReceitaSemVinculo
    form_class = ReceitaSemVinculoForm
    template_name = 'desktop/financeiro/receita_sem_vinculo/form_receita_sem_vinculo.html'
    pk_url_kwarg = 'pk'

    permissao_codename = "change_receitasemvinculo"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_financeiro')

    def form_valid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            receita = form.save()
            mensagem = "Receita sem vínculo atualizada com sucesso."
            messages.success(self.request, mensagem)

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        messages.success(self.request, "Receita sem vínculo atualizada com sucesso.")

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

class DeleteReceitaSemVinculoView(PermissaoUsuarioMixin, DeleteView):
    model = ReceitaSemVinculo
    template_name = ('desktop/financeiro/receita_sem_vinculo/delete_receita_sem_vinculo.html')
    permissao_codename = "delete_receitasemvinculo"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_success_url(self):
        return reverse_lazy('list_financeiro')

    def form_valid(self, form):
        mensagem = "Receita sem vínculo excluída com sucesso."

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            self.object.delete()

            messages.success(self.request, mensagem)

            return JsonResponse({"sucesso": True, "mensagem": mensagem})

        messages.success(self.request, mensagem)

        return super().form_valid(form)