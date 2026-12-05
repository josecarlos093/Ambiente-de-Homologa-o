import calendar
from django.views.generic import View, TemplateView, DetailView, ListView, CreateView, UpdateView
from datetime import timedelta
from django.utils import timezone
from usuarios.utils.permissions import PermissaoUsuarioMixin
from django.shortcuts import redirect
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils.dateparse import parse_date

from configuracao.models import DadosClinica
from usuarios.models import DentistaPerfil
from .models import Agendamento, Retorno, Encaixe, Compromisso
from .forms import AgendamentoForm, RetornoForm, EncaixeForm, CompromissoForm

ALTURA_LINHA_HORA_PX = 140

VISUALIZACOES_VALIDAS = {"dia", "semana"}
STATUS_CANCELADOS = {"1", "2"}

def parse_data(valor):
    if not valor:
        return None

    try:
        return parse_date(valor)
    except (TypeError, ValueError):
        return None


def mes_delta(data_referencia, quantidade):
    from dateutil.relativedelta import relativedelta

    return data_referencia + relativedelta(months=quantidade)

def feriados_nacionais(ano):
    try:
        import holidays
        brasil = holidays.Brazil(years=ano)

        return {data: nome for data, nome in brasil.items()}
    
    except ImportError:
        return {}

class DetailAgendaView(PermissaoUsuarioMixin, DetailView):
    model = Agendamento
    template_name = "desktop/agenda/detail_agenda.html"
    context_object_name = "agendamento"

    permissao_codename = "view_agendamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return (Agendamento.objects .select_related("paciente", "paciente__codigo_pais_celular", "dentista"))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        agendamento = self.object
        retorno = (Retorno.objects .filter(agendamento=agendamento, status=Retorno.Status.ABERTO) .order_by("-data_prevista") .first())

        paciente = agendamento.paciente
        dentista = agendamento.dentista
        celular = paciente.celular or ""
        ddi = (paciente.codigo_pais_celular.ddi if paciente.codigo_pais_celular else "")

        numero_celular = "".join(char for char in str(celular) if char.isdigit())
        codigo_pais = "".join(char for char in str(ddi) if char.isdigit())

        telefone = f"+{codigo_pais} {celular}".strip() if celular and codigo_pais else celular
        telefone_whatsapp = ""

        if numero_celular:
            telefone_whatsapp = (codigo_pais + numero_celular)

        context.update({
            "retorno": retorno,
            "telefone_paciente": telefone,
            "telefone_whatsapp": telefone_whatsapp,
            "dentista_nome": str(dentista),
        })

        return context

@method_decorator(require_POST, name='dispatch')
class AlterarStatusAgendaView(PermissaoUsuarioMixin, View):
    permissao_codename = "change_agendamento"
    grupos_permitidos = ["Recepcionista", "Dentista", "Administrador"]

    def post(self, request, pk):
        agendamento = get_object_or_404(Agendamento, pk=pk)
        novo_status = request.POST.get('status')

        status_validos = {str(valor) for valor, descricao in Agendamento._meta.get_field('status').choices}

        if novo_status not in status_validos:
            return JsonResponse({'success': False, 'message': 'Status inválido.'}, status=400)

        agendamento.status = novo_status
        agendamento.save(update_fields=['status'])

        return JsonResponse({
            'success': True,
            'message': 'Status atualizado com sucesso!',
            'status': agendamento.status,
            'status_display': agendamento.get_status_display()
        })
    

class AgendaView(PermissaoUsuarioMixin, TemplateView):
    template_name = "desktop/agenda/agenda.html"

    permissao_codename = "view_agendamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        visualizacao = self.get_visualizacao()
        referencia = self.get_data_referencia()
        dentista_id = self.get_dentista_id()
        hoje = timezone.localdate()
        dentistas = self.get_dentistas()
        dentista_selecionado = dentistas.filter(pk=dentista_id).first() if dentista_id else None
        hora_inicio, hora_fim = self.get_horarios_clinica()
        alertas = self.get_alertas_retorno(dentista_id)
        encaixes = self.get_encaixes(dentista_id)

        encaixes_urgentes = [encaixe for encaixe in encaixes if encaixe.urgente]

        context.update({
            "visualizacao": visualizacao,
            "hoje": hoje,
            "dentistas": dentistas,
            "dentista_selecionado": dentista_id,
            "dentista_nome_selecionado": str(dentista_selecionado) if dentista_selecionado else "",
            "hora_inicio_grade": hora_inicio,
            "hora_fim_grade": hora_fim,
            "alertas_retorno": alertas,
            "total_alertas_retorno": len(alertas),
            "retornos_vencidos": [retorno for retorno in alertas if retorno.data_prevista < hoje],
            "retornos_hoje": [retorno for retorno in alertas if retorno.data_prevista == hoje],
            "retornos_proximos": [retorno for retorno in alertas if hoje < retorno.data_prevista <= hoje + timedelta(days=7)],
            "encaixes": encaixes,
            "total_encaixes": len(encaixes),
            "encaixes_urgentes": encaixes_urgentes,
            "total_encaixes_urgentes": len(encaixes_urgentes),
        })

        if visualizacao == "mes":
            contexto = self.contexto_mes(referencia, dentista_id)
        else:
            dias = [referencia] if visualizacao == "dia" else self.dias_da_semana(referencia)
            contexto = self.contexto_grade(
                dias,
                dentista_id,
                visualizacao,
                referencia
            )

        context.update(contexto)

        return context

    def get_alertas_retorno(self, dentista_id=None):
        hoje = timezone.localdate()

        queryset = (
            Retorno.objects
            .select_related("paciente", "dentista", "agendamento")
            .filter(
                status=Retorno.Status.ABERTO,
                data_prevista__isnull=False,
                data_prevista__lte=hoje + timedelta(days=30)
            )
            .order_by("data_prevista")
        )

        if dentista_id:
            queryset = queryset.filter(dentista_id=dentista_id)

        return list(queryset)

    def get_encaixes(self, dentista_id=None):
        queryset = (
            Encaixe.objects
            .select_related("paciente", "dentista", "plano", "etiqueta")
            .order_by("-urgente", "-criado_em")
        )

        if dentista_id:
            queryset = queryset.filter(dentista_id=dentista_id)

        return list(queryset)

    @staticmethod
    def get_compromissos(data_inicio, data_fim, dentista_id=None):
        queryset = (
            Compromisso.objects
            .select_related("dentista")
            .filter(
                comeca_em__lte=data_fim,
                termina_em__gte=data_inicio
            )
            .order_by("comeca_em", "horario_inicio")
        )

        if dentista_id:
            queryset = queryset.filter(dentista_id=dentista_id)

        return list(queryset)

    def get_visualizacao(self):
        visualizacao = self.request.GET.get("visualizacao", "semana")

        if visualizacao not in VISUALIZACOES_VALIDAS:
            return "semana"

        return visualizacao

    def get_data_referencia(self):
        return parse_data(self.request.GET.get("data")) or timezone.localdate()

    def get_dentista_id(self):
        try:
            dentista_id = int(self.request.GET.get("dentista"))
        except (TypeError, ValueError):
            return None

        return dentista_id if dentista_id > 0 else None

    @staticmethod
    def get_horarios_clinica():
        clinica = DadosClinica.objects.first()

        if not clinica or not clinica.horario_inicio or not clinica.horario_fim:
            return 8 * 60, 18 * 60

        inicio = clinica.horario_inicio.hour * 60 + clinica.horario_inicio.minute
        fim = clinica.horario_fim.hour * 60 + clinica.horario_fim.minute

        return inicio, fim

    @staticmethod
    def get_dentistas():
        return DentistaPerfil.objects.all().order_by("pk")

    @staticmethod
    def get_agendamentos(data_inicio, data_fim, dentista_id=None):
        queryset = (
            Agendamento.objects
            .select_related("paciente", "dentista")
            .filter(data__range=(data_inicio, data_fim))
            .exclude(status__in=STATUS_CANCELADOS)
            .order_by("data", "horario_inicio")
        )

        if dentista_id:
            queryset = queryset.filter(dentista_id=dentista_id)

        return list(queryset)

    @staticmethod
    def get_profissionais_periodo(agendamentos, compromissos=None):
        profissionais = {}

        for agendamento in agendamentos:
            if agendamento.dentista_id:
                profissionais[agendamento.dentista.pk] = agendamento.dentista

        for compromisso in compromissos or []:
            if compromisso.dentista_id:
                profissionais[compromisso.dentista.pk] = compromisso.dentista

        return sorted(
            profissionais.values(),
            key=lambda dentista: str(dentista).lower()
        )

    @staticmethod
    def dias_da_semana(referencia):
        inicio = referencia - timedelta(days=referencia.weekday())

        return [
            inicio + timedelta(days=indice)
            for indice in range(7)
        ]

    @staticmethod
    def minutos_do_horario(horario):
        return horario.hour * 60 + horario.minute

    def contexto_grade(self, dias, dentista_id, visualizacao, referencia):
        agendamentos = self.get_agendamentos(
            dias[0],
            dias[-1],
            dentista_id
        )

        compromissos = self.get_compromissos(
            dias[0],
            dias[-1],
            dentista_id
        )

        profissionais = (
            self.get_profissionais_periodo(agendamentos, compromissos)
            if not dentista_id else []
        )

        total_colunas = max(len(profissionais), 1)

        indice_profissional = {
            dentista.pk: indice
            for indice, dentista in enumerate(profissionais)
        }

        inicio_grade, fim_grade = self.get_horarios_clinica()
        total_minutos = fim_grade - inicio_grade

        if total_minutos <= 0:
            total_minutos = 60

        pixels_por_minuto = ALTURA_LINHA_HORA_PX / 60
        altura_grade_px = total_minutos * pixels_por_minuto
        largura_coluna = 100 / total_colunas

        eventos = []

        # AGENDAMENTOS
        for agendamento in agendamentos:
            horario_inicio = agendamento.horario_inicio
            horario_fim = (
                agendamento.horario_fim
                or agendamento.calcular_horario_fim()
            )

            if not horario_inicio or not horario_fim:
                continue

            minutos_inicio = self.minutos_do_horario(horario_inicio)
            minutos_fim = self.minutos_do_horario(horario_fim)

            inicio = minutos_inicio - inicio_grade
            fim = minutos_fim - inicio_grade

            if fim <= 0 or inicio >= total_minutos:
                continue

            inicio_visivel = max(inicio, 0)
            fim_visivel = min(fim, total_minutos)

            coluna = indice_profissional.get(
                agendamento.dentista_id, 0
            )

            eventos.append({
                "agendamento": agendamento,
                "compromisso": None,
                "data": agendamento.data,
                "top": round(inicio_visivel * pixels_por_minuto, 2),
                "altura": round((fim_visivel - inicio_visivel) * pixels_por_minuto, 2),
                "left_pct": round(coluna * largura_coluna, 2),
                "largura_pct": round(largura_coluna, 2),
                "duracao_minutos": minutos_fim - minutos_inicio,
                "dia_inteiro": False,
            })

        # COMPROMISSOS
        for compromisso in compromissos:
            dia_atual = max(compromisso.comeca_em, dias[0])
            ultimo_dia = min(compromisso.termina_em, dias[-1])

            while dia_atual <= ultimo_dia:
                if compromisso.dia_inteiro:
                    coluna = indice_profissional.get(
                        compromisso.dentista_id, 0
                    )

                    eventos.append({
                        "agendamento": None,
                        "compromisso": compromisso,
                        "data": dia_atual,
                        "top": 0,
                        "altura": round(total_minutos * pixels_por_minuto, 2),
                        "left_pct": round(coluna * largura_coluna, 2),
                        "largura_pct": round(largura_coluna, 2),
                        "duracao_minutos": total_minutos,
                        "dia_inteiro": True,
                    })

                    dia_atual += timedelta(days=1)
                    continue

                if not compromisso.horario_inicio or not compromisso.horario_fim:
                    dia_atual += timedelta(days=1)
                    continue

                horario_inicio = (
                    compromisso.horario_inicio
                    if dia_atual == compromisso.comeca_em
                    else timezone.datetime.strptime("00:00", "%H:%M").time()
                )

                horario_fim = (
                    compromisso.horario_fim
                    if dia_atual == compromisso.termina_em
                    else timezone.datetime.strptime("23:59", "%H:%M").time()
                )

                minutos_inicio = self.minutos_do_horario(horario_inicio)
                minutos_fim = self.minutos_do_horario(horario_fim)

                inicio = minutos_inicio - inicio_grade
                fim = minutos_fim - inicio_grade

                if fim > 0 and inicio < total_minutos:
                    inicio_visivel = max(inicio, 0)
                    fim_visivel = min(fim, total_minutos)

                    coluna = indice_profissional.get(
                        compromisso.dentista_id, 0
                    )

                    eventos.append({
                        "agendamento": None,
                        "compromisso": compromisso,
                        "data": dia_atual,
                        "top": round(inicio_visivel * pixels_por_minuto, 2),
                        "altura": round((fim_visivel - inicio_visivel) * pixels_por_minuto, 2),
                        "left_pct": round(coluna * largura_coluna, 2),
                        "largura_pct": round(largura_coluna, 2),
                        "duracao_minutos": minutos_fim - minutos_inicio,
                        "dia_inteiro": False,
                    })

                dia_atual += timedelta(days=1)

        eventos.sort(
            key=lambda evento: (
                evento["data"],
                evento["top"]
            )
        )

        data_anterior, data_seguinte, label_periodo = self.get_navegacao(
            dias,
            visualizacao,
            referencia
        )

        agora_top_pct = self.get_agora_top_pct(
            dias,
            total_minutos,
            inicio_grade
        )

        feriados = self.get_feriados(dias)

        dias_info = [
            {
                "data": dia,
                "feriado": feriados.get(dia)
            }
            for dia in dias
        ]

        horas_grade = []
        hora_atual = inicio_grade

        while hora_atual < fim_grade:
            hora = hora_atual // 60
            minuto = hora_atual % 60
            horas_grade.append(f"{hora:02d}h{minuto:02d}")
            hora_atual += 60

        return {
            "dias_semana": dias,
            "dias_info": dias_info,
            "data_anterior": data_anterior.isoformat(),
            "data_seguinte": data_seguinte.isoformat(),
            "data_atual": dias[0].isoformat(),
            "label_periodo": label_periodo,
            "horas_grade": horas_grade,
            "altura_grade_px": round(altura_grade_px, 2),
            "hora_inicio_grade": f"{inicio_grade // 60:02d}:{inicio_grade % 60:02d}",
            "intervalo_grade_minutos": 15,
            "agora_top_pct": agora_top_pct,
            "eventos": eventos,
            "profissionais_periodo": profissionais,
            "total_colunas_profissional": total_colunas,
            "divisores_profissional": [
                indice * largura_coluna
                for indice in range(1, total_colunas)
            ],
            "periodo_inicio": dias[0].isoformat(),
            "periodo_fim": dias[-1].isoformat(),
        }

    @staticmethod
    def get_navegacao(dias, visualizacao, referencia):
        if visualizacao == "dia":
            return (
                referencia - timedelta(days=1),
                referencia + timedelta(days=1),
                dias[0]
            )

        return (
            dias[0] - timedelta(days=7),
            dias[0] + timedelta(days=7),
            dias[3]
        )

    @staticmethod
    def get_agora_top_pct(dias, total_minutos, inicio_grade):
        agora = timezone.localtime()
        minutos = agora.hour * 60 + agora.minute - inicio_grade

        if agora.date() in dias and 0 <= minutos <= total_minutos:
            return minutos / total_minutos * 100

        return None

    @staticmethod
    def get_feriados(dias):
        anos = {dia.year for dia in dias}
        feriados = {}

        for ano in anos:
            feriados.update(feriados_nacionais(ano))

        return feriados

    def contexto_mes(self, referencia, dentista_id):
        primeiro_dia = referencia.replace(day=1)

        semanas = calendar.Calendar(firstweekday=0).monthdatescalendar(
            referencia.year,
            referencia.month
        )

        data_inicio = semanas[0][0]
        data_fim = semanas[-1][-1]

        agendamentos = self.get_agendamentos(data_inicio, data_fim, dentista_id)
        compromissos = self.get_compromissos(data_inicio, data_fim, dentista_id)

        profissionais = (
            self.get_profissionais_periodo(agendamentos, compromissos)
            if not dentista_id else []
        )

        agendamentos_por_dia = {}
        compromissos_por_dia = {}

        for agendamento in agendamentos:
            agendamentos_por_dia.setdefault(agendamento.data, []).append(agendamento)

        for compromisso in compromissos:
            dia_atual = max(compromisso.comeca_em, data_inicio)
            ultimo_dia = min(compromisso.termina_em, data_fim)

            while dia_atual <= ultimo_dia:
                compromissos_por_dia.setdefault(dia_atual, []).append(compromisso)
                dia_atual += timedelta(days=1)

        semanas_mes = [
            [
                {
                    "data": dia,
                    "fora_do_mes": dia.month != referencia.month,
                    "agendamentos": agendamentos_por_dia.get(dia, []),
                    "compromissos": compromissos_por_dia.get(dia, []),
                }
                for dia in semana
            ]
            for semana in semanas
        ]

        return {
            "semanas_mes": semanas_mes,
            "data_anterior": mes_delta(primeiro_dia, -1).isoformat(),
            "data_seguinte": mes_delta(primeiro_dia, 1).isoformat(),
            "data_atual": primeiro_dia.isoformat(),
            "label_periodo": primeiro_dia,
            "periodo_inicio": data_inicio.isoformat(),
            "periodo_fim": data_fim.isoformat(),
            "mostrar_profissional_mes": len(profissionais) > 1,
        }

class CreateAgendamentoView(PermissaoUsuarioMixin, CreateView):
    model = Agendamento
    form_class = AgendamentoForm
    template_name = 'desktop/agenda/create_agenda.html'
    success_url = reverse_lazy('agenda')

    permissao_codename = "add_agendamento"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['retorno_form'] = kwargs.get(
            'retorno_form',
            RetornoForm(self.request.POST or None)
        )

        data_get = self.request.GET.get('data', '')
        hora_get = self.request.GET.get('horario_inicio', '')

        context['compromisso_form'] = kwargs.get(
            'compromisso_form',
            CompromissoForm(initial={
                'comeca_em': data_get,
                'termina_em': data_get,
                'horario_inicio': hora_get,
            })
        )

        return context

    def get_initial(self):
        initial = super().get_initial()
        initial['data'] = self.request.GET.get('data', '')
        initial['horario_inicio'] = self.request.GET.get('horario_inicio', '')
        return initial

    def form_valid(self, form):
        retorno_form = RetornoForm(self.request.POST)
        compromisso_form = CompromissoForm(self.request.POST)

        tipo_retorno = self.request.POST.get('tipo_retorno')

        cadastrar_compromisso = bool(
            self.request.POST.get('titulo')
            or self.request.POST.get('dia_inteiro')
        )

        if tipo_retorno and not retorno_form.is_valid():
            return self.render_to_response(
                self.get_context_data(
                    form=form,
                    retorno_form=retorno_form,
                    compromisso_form=compromisso_form
                )
            )

        if cadastrar_compromisso and not compromisso_form.is_valid():
            return self.render_to_response(
                self.get_context_data(
                    form=form,
                    retorno_form=retorno_form,
                    compromisso_form=compromisso_form
                )
            )

        try:
            with transaction.atomic():

                if cadastrar_compromisso:
                    compromisso = compromisso_form.save(commit=False)

                    if not compromisso.dentista_id:
                        compromisso.dentista = form.cleaned_data['dentista']

                    compromisso.save()

                self.object = form.save()

                if tipo_retorno:
                    retorno = retorno_form.save(commit=False)
                    retorno.agendamento = self.object
                    retorno.paciente = self.object.paciente
                    retorno.dentista = self.object.dentista
                    retorno.save()

            mensagem = 'Agendamento criado com sucesso!'

            messages.success(self.request, mensagem)

            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'sucesso': True,
                    'mensagem': mensagem,
                    'redirect': str(self.success_url)
                })

            return super().form_valid(form)

        except Exception as e:
            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'sucesso': False,
                    'erros': {
                        '__all__': [str(e)]
                    }
                }, status=400)

            form.add_error(None, str(e))

            return self.render_to_response(
                self.get_context_data(
                    form=form,
                    retorno_form=retorno_form,
                    compromisso_form=compromisso_form
                )
            )

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [
                    str(mensagem)
                    for mensagem in mensagens_erro
                ]

            return JsonResponse({
                'sucesso': False,
                'erros': erros
            }, status=400)

        messages.error(self.request, 'Verifique os dados informados no agendamento.')

        return super().form_invalid(form)

class ListRetornoView(PermissaoUsuarioMixin, ListView):
    model = Retorno
    template_name = 'desktop/agenda/retorno/list_retorno.html'
    context_object_name = 'retornos'
    
    permissao_codename = "view_retorno"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        queryset = Retorno.objects.select_related('paciente', 'dentista', 'agendamento')
        dentista_id = self.request.GET.get('dentista')

        if dentista_id:
            queryset = queryset.filter(dentista_id=dentista_id)

        return queryset.order_by('-id')
    
class CreateRetornoView(PermissaoUsuarioMixin, CreateView):
    model = Retorno
    form_class = RetornoForm
    template_name = 'desktop/agenda/retorno/create_retorno.html'
    success_url = reverse_lazy('agenda')

    permissao_codename = "add_retorno"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def dispatch(self, request, *args, **kwargs):
        self.agendamento = None
        agendamento_id = kwargs.get('agendamento_id')

        if agendamento_id:
            self.agendamento = get_object_or_404(Agendamento, pk=agendamento_id)

        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()

        if self.agendamento:
            initial.update({'paciente': self.agendamento.paciente_id, 'dentista': self.agendamento.dentista_id})

        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)

        if self.agendamento:
            form.fields['paciente'].disabled = True
            form.fields['dentista'].disabled = True
            form.fields['agendamento'].disabled = True
            form.fields['agendamento'].initial = self.agendamento.pk

        return form

    def form_valid(self, form):
        if self.agendamento:
            form.instance.agendamento = self.agendamento
            form.instance.paciente = self.agendamento.paciente
            form.instance.dentista = self.agendamento.dentista

        form.save()

        mensagem = 'Retorno cadastrado com sucesso!'
        messages.success(self.request, mensagem)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"sucesso": True, "mensagem": mensagem, "redirect": str(self.success_url)})

        return redirect(self.success_url)

    def form_invalid(self, form):
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({"sucesso": False, "erros": erros}, status=400)

        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['agendamento'] = self.agendamento
        context['retorno_vinculado'] = bool(self.agendamento)

        return context

@method_decorator(require_POST, name='dispatch')
class AlterarStatusRetornoView(PermissaoUsuarioMixin, View):
    permissao_codename = "change_retorno"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, pk):
        retorno = get_object_or_404(Retorno, pk=pk)
        novo_status = request.POST.get('status')

        if novo_status not in [Retorno.Status.ABERTO, Retorno.Status.CONCLUIDO]:
            return JsonResponse({'success': False, 'message': 'Status inválido!'}, status=400)

        retorno.status = novo_status

        Retorno.objects.filter(pk=retorno.pk).update(status=novo_status)

        return JsonResponse({'success': True, 'status': retorno.status, 'status_display': retorno.get_status_display(), 'message': 'Status atualizado com sucesso!'})

@method_decorator(require_POST, name='dispatch')
class DeleteRetornoView(PermissaoUsuarioMixin, View):
    permissao_codename = "delete_retorno"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, pk):
        retorno = get_object_or_404(Retorno, pk=pk)
        retorno.delete()

        return JsonResponse({'success': True, 'message': 'Retorno excluído com sucesso!'})

class ListEncaixeView(PermissaoUsuarioMixin, ListView):
    model = Encaixe
    template_name = 'desktop/agenda/encaixe/list_encaixe.html'
    context_object_name = 'encaixes'

    permissao_codename = "view_encaixe"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        queryset = Encaixe.objects.select_related('paciente', 'dentista', 'plano', 'etiqueta')
        dentista_id = self.request.GET.get('dentista')

        if dentista_id:
            queryset = queryset.filter(dentista_id=dentista_id)

        return queryset.order_by('-criado_em')

class CreateEncaixeView(PermissaoUsuarioMixin, CreateView):
    model = Encaixe
    form_class = EncaixeForm
    template_name = 'desktop/agenda/encaixe/form_encaixe.html'
    success_url = reverse_lazy('agenda')

    permissao_codename = "add_encaixe"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        encaixe = form.save()

        mensagem = 'Encaixe cadastrado com sucesso!'
        messages.success(self.request, mensagem)

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'sucesso': True, 'mensagem': mensagem, 'redirect': str(self.success_url)})

        return redirect(self.success_url)

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({'sucesso': False, 'erros': erros}, status=400)

        return super().form_invalid(form)

class UpdateEncaixeView(PermissaoUsuarioMixin, UpdateView):
    model = Encaixe
    form_class = EncaixeForm
    template_name = 'desktop/agenda/encaixe/form_encaixe.html'
    success_url = reverse_lazy('agenda')

    permissao_codename = "change_encaixe"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def form_valid(self, form):
        encaixe = form.save()

        mensagem = 'Encaixe atualizado com sucesso!'
        messages.success(self.request, mensagem)

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'sucesso': True, 'mensagem': mensagem, 'redirect': str(self.success_url)})

        return redirect(self.success_url)

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            erros = {}

            for campo, mensagens_erro in form.errors.items():
                erros[campo] = [str(mensagem) for mensagem in mensagens_erro]

            return JsonResponse({'sucesso': False, 'erros': erros}, status=400)

        return super().form_invalid(form)

@method_decorator(require_POST, name='dispatch')
class DeleteEncaixeView(PermissaoUsuarioMixin, View):
    permissao_codename = "delete_encaixe"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def post(self, request, pk):
        encaixe = get_object_or_404(Encaixe, pk=pk)
        encaixe.delete()

        return JsonResponse({'success': True, 'message': 'Encaixe excluído com sucesso!'})

class DetailCompromissoView(PermissaoUsuarioMixin, DetailView):
    model = Compromisso
    template_name = 'desktop/agenda/compromisso/detail_compromisso.html'
    context_object_name = 'compromisso'

    permissao_codename = "view_compromisso"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_queryset(self):
        return (Compromisso.objects.select_related('dentista'))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['dentista_nome'] = str(self.object.dentista)

        return context

class CreateCompromissoView(PermissaoUsuarioMixin, CreateView):
    model = Compromisso
    form_class = CompromissoForm
    template_name = 'desktop/agenda/create_agenda.html'
    success_url = reverse_lazy('agenda')

    permissao_codename = "add_compromisso"
    grupos_permitidos = ["Administrador", "Dentista", "Recepcionista"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['compromisso_form'] = context['form']
        context['form'] = AgendamentoForm()
        context['retorno_form'] = RetornoForm()

        return context

    def form_valid(self, form):
        self.object = form.save()
        mensagem = 'Compromisso cadastrado com sucesso!'
        messages.success(self.request, mensagem)

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'sucesso': True, 'mensagem': mensagem, 'redirect': str(self.success_url)})

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            erros = {campo: [str(mensagem) for mensagem in mensagens_erro] for campo, mensagens_erro in form.errors.items()}
            return JsonResponse({'sucesso': False, 'erros': erros}, status=400)

        messages.error(self.request, 'Verifique os dados informados no compromisso.')
        return super().form_invalid(form)