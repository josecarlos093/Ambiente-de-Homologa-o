from django.urls import path
from . import views

urlpatterns = [
    path('', views.ListPacienteView.as_view(), name='list_pacientes'),
    path('paciente/<int:pk>', views.DetailFichaPacienteView.as_view(), name="ficha_paciente"),
    path('paciente/<int:pk>/sobre', views.DetailSobrePacienteView.as_view(), name="detail_sobre_paciente"),
    path('criar', views.CreatePacienteView.as_view(), name='create_paciente'),
    path('pacientes/<int:pk>/atualizar', views.UpdatePacienteView.as_view(), name='update_paciente'),
    path('paciente/delete/<int:pk>/', views.DeletePacienteView.as_view(), name='delete_paciente'),

    path('foto-tratamento/<int:pk>/visualizar/', views.VisualizarFotoTratamentoView.as_view(), name='visualizar_foto_tratamento'),
    path('paciente/<int:paciente_id>/fotos-tratamentos/', views.FotoTratamentoListView.as_view(), name='fotos_tratamentos'),
    path('paciente/<int:paciente_id>/fotos-tratamentos/adicionar/', views.FotoTratamentoCreateView.as_view(),name='adicionar_foto_tratamento'),
    path('paciente/<int:paciente_id>/foto-tratamento/<int:pk>/atualizar/', views.FotoTratamentoUpdateView.as_view(),name='atualizar_foto_tratamento'),
    path('foto-tratamento/<int:pk>/delete/', views.FotoTratamentoDeleteView.as_view(), name='delete_foto_tratamento'),
    path('orcamento/<int:orcamento_id>/visualizar/', views.OrcamentoDetailView.as_view(), name='detail_orcamento'),
    path('paciente/<int:paciente_pk>/orcamentos/', views.ListOrcamentoView.as_view(), name='list_orcamento'),
    path('paciente/<int:paciente_id>/orcamento/criar/', views.OrcamentoCreateView.as_view(), name='criar_orcamento'),
    path('orcamento/<int:orcamento_id>/delete/', views.OrcamentoDeleteView.as_view(), name='delete_orcamento'),

    path('pacientes/<int:paciente_id>/debitos/', views.DebitosPacienteView.as_view(), name='paciente_debitos'),
    path('pacientes/<int:paciente_id>/debitos/<int:debito_id>/', views.DetalheDebitoPacienteView.as_view(),name='paciente_detalhe_debito'),
    path('pacientes/<int:paciente_id>/orcamentos/<int:orcamento_id>/gerar-debito/', views.GerarDebitoPacienteView.as_view(),name='paciente_gerar_debito'),
    path('pacientes/<int:paciente_id>/debitos/<int:debito_id>/quitar/', views.QuitarDebitoPacienteView.as_view(), name='paciente_quitar_debito'),

    path('paciente/<int:paciente_id>/', views.ListaAnamnesesView.as_view(), name='lista'),
    path('paciente/<int:paciente_id>/iniciar/<int:anamnese_id>/', views.IniciarAnamneseView.as_view(), name='iniciar'),
    path('profissional/<uuid:codigo>/', views.PreencherProfissionalView.as_view(), name='preencher_profissional'),
    path('paciente/<int:paciente_id>/gerar-link/<int:anamnese_id>/', views.GerarLinkPacienteView.as_view(), name='gerar_link'),
    path('responder/<uuid:codigo>/', views.PreencherPacienteView.as_view(), name='preencher_paciente'),
    path('sucesso-profissional/', views.SucessoProfissionalView.as_view(), name='sucesso_profissional'),
    path('sucesso/', views.SucessoPacienteView.as_view(), name='sucesso_paciente'),
    path('detalhes/<int:pk>/', views.DetalhesAnamneseView.as_view(), name='detalhes'),
    path('deletar_anamnese/<int:anamnese_id>/deletar/', views.DeleteFormularioView.as_view(), name='delete_formulario'),

]