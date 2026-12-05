from django.contrib.auth.models import Permission

def calcular_permissoes_usuario(usuario):

    permissoes_grupo = Permission.objects.filter(
        group__user=usuario
    ).distinct()

    total = permissoes_grupo.count()

    usadas = usuario.user_permissions.filter(
        id__in=permissoes_grupo
    ).count()

    return usadas, total