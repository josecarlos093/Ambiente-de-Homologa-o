from django.urls import path
from . import views

urlpatterns = [
    path("", views.AgendaView.as_view(), name="agenda"),
    path('agenda/visualizar/<int:pk>/', views.DetailAgendaView.as_view(), name='detail_agenda'),
    path('criar/', views.CreateAgendamentoView.as_view(), name='create_agenda'),
    path('agenda/<int:pk>/alterar-status/', views.AlterarStatusAgendaView.as_view(), name='alterar_status_agenda'),
    path('retornos/', views.ListRetornoView.as_view(), name='list_retorno'),
    path('retornos/criar/', views.CreateRetornoView.as_view(), name='create_retorno'),
    path('retorno/<int:pk>/alterar-status/', views.AlterarStatusRetornoView.as_view(), name='alterar_status_retorno'),
    path('retorno/<int:pk>/deletar/', views.DeleteRetornoView.as_view(), name='delete_retorno'),
    path('encaixe/cadastrar/', views.CreateEncaixeView.as_view(), name='create_encaixe'),
    path('encaixe/<int:pk>/editar/', views.UpdateEncaixeView.as_view(), name='update_encaixe'),
    path('encaixe/listar/', views.ListEncaixeView.as_view(), name='list_encaixe'),
    path('encaixe/<int:pk>/deletar/', views.DeleteEncaixeView.as_view(), name='delete_encaixe'),
    path('compromisso/<int:pk>/visualizar/', views.DetailCompromissoView.as_view(), name='detail_compromisso'),
    path('compromissos/novo/', views.CreateCompromissoView.as_view(), name='create_compromisso'), 
    ]