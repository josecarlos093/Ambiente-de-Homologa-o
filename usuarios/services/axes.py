from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from axes.models import AccessAttempt
from axes.handlers.proxy import AxesProxyHandler

def tempo_restante_bloqueio(request):
    if not AxesProxyHandler.is_locked(request):
        return 0
    username = request.POST.get("username") or request.GET.get("username")
    if not username:
        return 0
    tentativa = (AccessAttempt.objects .filter(username=username) .order_by("-attempt_time") .first())
    if not tentativa:
        return 0
    desbloqueio = tentativa.attempt_time + timedelta(hours=settings.AXES_COOLOFF_TIME)
    restante = (desbloqueio - timezone.now()).total_seconds()
    return max(0, int(restante))

def limpar_tentativas_expiradas():
    cooldown_hours = getattr(settings, 'AXES_COOLOFF_TIME', 0.5)
    limite = timezone.now() - timedelta(hours=cooldown_hours)
    apagados = AccessAttempt.objects.filter(attempt_time__lt=limite).delete()
    return apagados[0]