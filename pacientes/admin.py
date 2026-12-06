from django.contrib import admin
from .models import Pais

@admin.register(Pais)
class PaisAdmin(admin.ModelAdmin):
    list_display = ('nome', 'sigla', 'ddi')
    search_fields = ('nome', 'sigla', 'ddi')
    ordering = ('nome',)