from django.urls import path
from . import views

urlpatterns = [
    path('', views.ConfiguracaoView.as_view(), name='configuracao'),
    path('ver_dados_clinica/', views.DetailDadosClinicaView.as_view(), name='detail_dados_clinica'),
    path('editar_dados_clinica', views.UpdateDadosClinicaView.as_view(), name='update_dados_clinica'),

    path('categorias', views.ListCategoriaView.as_view(), name='list_categoria'),
    path('criar_categoria', views.CreateCategoriaView.as_view(), name='create_categoria'),
    path('editar_categoria/<int:pk>/editar', views.UpdateCategoriaView.as_view(), name='update_categoria'),
    path('deletar_categoria/<int:pk>/deletar', views.DeleteCategoriaView.as_view(), name='delete_categoria'),

    path('cadeiras', views.ListCadeiraView.as_view(), name='list_cadeira'),
    path('criar_cadeira', views.CreateCadeiraView.as_view(), name='create_cadeira'),
    path('editar_cadeira/<int:pk>/editar', views.UpdateCadeiraView.as_view(), name='update_cadeira'),
    path('deletar_cadeira/<int:pk>/deletar', views.DeleteCadeiraView.as_view(), name='delete_cadeira'),

    path('etiqueta', views.ListEtiquetaView.as_view(), name='list_etiqueta'),
    path('criar_etiqueta', views.CreateEtiquetaView.as_view(), name='create_etiqueta'),
    path('editar_etiqueta/<int:pk>/editar', views.UpdateEtiquetaView.as_view(), name='update_etiqueta'),
    path('deletar_etiqueta/<int:pk>/deletar', views.DeleteEtiquetaView.as_view(), name='delete_etiqueta'),

    path('como_chegou', views.ListComoChegouView.as_view(), name='list_como_chegou'),
    path('criar_como_chegou', views.CreateComoChegouView.as_view(), name='create_como_chegou'),
    path('editar_como_chegou/<int:pk>/editar', views.UpdateComoChegouView.as_view(), name='update_como_chegou'),
    path('deletar_como_chegou/<int:pk>/deletar', views.DeleteComoChegouView.as_view(), name='delete_como_chegou'),

    path('caixas', views.ListCaixaView.as_view(), name='list_caixa'),
    path('criar_caixa', views.CreateCaixaView.as_view(), name='create_caixa'),
    path('editar_caixa/<int:pk>/editar', views.UpdateCaixaView.as_view(), name='update_caixa'),
    path('deletar_caixa/<int:pk>/deletar', views.DeleteCaixaView.as_view(), name='delete_caixa'),

    path('especialidades', views.ListEspecialidadeView.as_view(), name='list_especialidade'),
    path('criar_especialidade', views.CreateEspecialidadeView.as_view(), name='create_especialidade'),
    path('editar_especialidade/<int:pk>/editar', views.UpdateEspecialidadeView.as_view(), name='update_especialidade'),
    path('deletar_especialidade/<int:pk>/deletar', views.DeleteEspecialidadeView.as_view(), name='delete_especialidade'),

    path('ver_tratamentos/<int:pk>/', views.DetailTratamentoView.as_view(), name='detail_tratamento'),
    path('tratamentos/', views.ListTratamentoView.as_view(), name='list_tratamento'),
    path('criar_tratamento', views.CreateTratamentoView.as_view(), name='create_tratamento'),
    path('editar_tratamento/<int:pk>/editar', views.UpdateTratamentoView.as_view(), name='update_tratamento'),
    path('deletar_tratamento/<int:pk>/deletar', views.DeleteTratamentoView.as_view(), name='delete_tratamento'),

    path("planos/<int:pk>/", views.DetailPlanoView.as_view(), name="detail_plano"),
    path("planos/", views.ListPlanoView.as_view(), name="list_plano"),
    path("planos/novo/", views.CreatePlanoView.as_view(), name="create_plano"),
    path("planos/<int:pk>/editar/", views.UpdatePlanoView.as_view(), name="update_plano"),
    path("planos/<int:pk>/deletar/", views.DeletePlanoView.as_view(), name="delete_plano"),

    path("ver_anamnese/<int:pk>/visualizar/", views.DetailAnamneseView.as_view(), name="detail_anamnese"),
    path('anamnese', views.ListAnamneseView.as_view(), name='list_anamnese'),
    path('criar_anamnese', views.CreateAnamneseView.as_view(), name='create_anamnese'),
    path('editar_anamnese/<int:pk>/editar', views.UpdateAnamneseView.as_view(), name='update_anamnese'),
    path('deletar_anamnese/<int:pk>/deletar', views.DeleteAnamneseView.as_view(), name='delete_anamnese'),

    path("pergunta_anamnese", views.ListPerguntaAnamneseView.as_view(), name="list_pergunta_anamnese"),
    path('criar_pergunta_anamnese', views.CreatePerguntaAnamneseView.as_view(), name='create_pergunta_anamnese'),
    path('editar_pergunta_anamnese/<int:pk>/editar', views.UpdatePerguntaAnamneseView.as_view(), name='update_pergunta_anamnese'),
    path('deletar_pergunta_anamnese/<int:pk>/deletar', views.DeletePerguntaAnamneseView.as_view(), name='delete_pergunta_anamnese'),
    path("anamnese/<int:pk>/perguntas/<int:pergunta_id>/alternar/", views.AlternarPerguntaAnamneseView.as_view(),name="alternar_pergunta_anamnese"),

    path('contratos', views.ListModeloContratoView.as_view(), name='list_contrato'),
    path('novo/', views.CreateModeloContratoView.as_view(), name='create_modelo_contrato'),
    path('modelo/<int:pk>/editar/', views.UpdateModeloContratoView.as_view(), name='update_modelo_contrato'),
    path('modelo/<int:pk>/excluir/', views.DeleteModeloContratoView.as_view(), name='delete_modelo_contrato'),
path(
    'contratos/<int:pk>/',
    views.DetailContratoView.as_view(),
    name='detail_contrato'
),
    path(
        'gerar/<int:pk>/',
        views.gerar_contrato,
        name='gerar_contrato'
    ),
]