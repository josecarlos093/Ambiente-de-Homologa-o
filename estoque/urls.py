from django.urls import path
from . import views

urlpatterns = [
    path("estoque/", views.ListEstoqueView.as_view(),name="list_estoque"),
    path("estoque/produto/<int:pk>/", views.DetailProdutoView.as_view(), name="detail_produto"),
    path("estoque/produto/novo/", views.CreateProdutoView.as_view(), name="create_produto"),
    path("estoque/produto/<int:pk>/editar/", views.UpdateProdutoView.as_view(), name="update_produto"),
    path("estoque/produto/<int:pk>/excluir/", views.DeleteProdutoView.as_view(), name="delete_produto"),
    path("estoque/produto/<int:pk>/retirar/", views.CreateRetirarEstoqueView.as_view(), name="create_retirar_estoque"),
    path("estoque/retiradas/", views.ListRetiradasProdutoView.as_view(), name="list_retiradas_produto"),
    path('Exportar_Estoque_Excel/', views.ExportarEstoqueExcelView.as_view(), name='exportar_estoque_excel'),
]