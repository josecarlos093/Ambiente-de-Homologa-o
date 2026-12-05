from django.urls import path
from . import views

urlpatterns = [
    path("financeiro/", views.FinanceiroView.as_view(),name="list_financeiro"),
    path('despesa/visualizar/<int:pk>/', views.DetailDespesaView.as_view(), name='detail_despesa'),
    path('despesa/criar/', views.CreateDespesaView.as_view(), name='create_despesa'),
    path('despesa/atualizar/<int:pk>/', views.UpdateDespesaView.as_view(), name='update_despesa'),
    path('despesa/excluir/<int:pk>/', views.DeleteDespesaView.as_view(), name='delete_despesa'),
    
    path('receita-sem-vinculo/visualizar/<int:pk>/', views.DetailReceitaSemVinculoView.as_view(), name='detail_receita_sem_vinculo'),
    path('receita-sem-vinculo/criar/', views.CreateReceitaSemVinculoView.as_view(), name='create_receita_sem_vinculo'), 
    path('receita-sem-vinculo/atualizar/<int:pk>/', views.UpdateReceitaSemVinculoView.as_view(), name='update_receita_sem_vinculo'),
    path('receita-sem-vinculo/excluir/<int:pk>/', views.DeleteReceitaSemVinculoView.as_view(), name='delete_receita_sem_vinculo'),
]