from django.urls import path
from . import views

urlpatterns = [
    path('', views.RedirecionarPosLoginView.as_view(), name='redirecionar_pos_login'),
    path('alterar_senha', views.AlterarSenhaView.as_view(), name='alterar_senha'),
    
    path('<int:pk>/visualizar/', views.DetailUsuarioView.as_view(), name='detail_usuario'),
    path("listar/", views.ListUsuariosView.as_view(), name="list_usuarios"),
    path('criar/', views.CreateUsuarioView.as_view(), name='create_usuario'),
    path('<int:pk>/editar', views.UpdateUsuarioView.as_view(), name='update_usuario'),
    path('<int:pk>/apagar', views.DeleteUsuarioView.as_view(), name='delete_usuario'),
    path('usuarios/permissoes-grupo/', views.PermissoesGrupoView.as_view(), name='permissoes_grupo'),

    path('minha-conta/', views.MinhaContaView.as_view(), name='minha_conta'),
    path('minha-conta/editar/', views.UpdateMinhaContaView.as_view(), name='update_minha_conta'),

]