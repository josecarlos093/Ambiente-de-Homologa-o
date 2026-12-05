from django.http import JsonResponse
from django.urls import reverse
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.shortcuts import redirect

class PermissaoUsuarioMixin(LoginRequiredMixin, UserPassesTestMixin):
    permissao_codename = None
    permissao_app = None
    grupos_permitidos = []

    mensagem_sem_permissao = ("Você não tem permissão para acessar esta página.")
    raise_exception = False

    def tem_permissao_usuario(self):
        user = self.request.user

        if not self.permissao_codename:
            return False

        permissoes = user.user_permissions.filter(codename=self.permissao_codename)

        if self.permissao_app:
            permissoes = permissoes.filter(content_type__app_label=self.permissao_app)

        return permissoes.exists()

    def pertence_grupo(self):
        user = self.request.user

        if not self.grupos_permitidos:
            return False

        return user.groups.filter(name__in=self.grupos_permitidos).exists()

    def test_func(self):
        return (self.pertence_grupo() and self.tem_permissao_usuario())

    def handle_no_permission(self):
        messages.error(self.request, self.mensagem_sem_permissao)

        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"redirecionar": True, "url": reverse("agenda")})

        return redirect("agenda")
