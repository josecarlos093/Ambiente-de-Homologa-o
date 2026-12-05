import re
from datetime import date

class Pre_Formatacao_Dos_Campos:

    @staticmethod
    def _somente_numeros(valor):
        if not valor:
            return ''
        return re.sub(r'\D', '', str(valor))

    @staticmethod
    def cpf_formatado(cpf):
        cpf = Pre_Formatacao_Dos_Campos._somente_numeros(cpf)
        if len(cpf) != 11:
            return ''
        return f'{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}'

    @staticmethod
    def cnpj_formatado(cnpj):
        cnpj = Pre_Formatacao_Dos_Campos._somente_numeros(cnpj)
        if len(cnpj) != 14:
            return ''
        return f'{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}'

    @staticmethod
    def telefone_formatado(numero, codigo_pais=None):
        numero = Pre_Formatacao_Dos_Campos._somente_numeros(numero)
        if not numero:
            return ''

        if len(numero) == 11:
            numero_fmt = f'({numero[:2]}) {numero[2:7]}-{numero[7:]}'
        elif len(numero) == 10:
            numero_fmt = f'({numero[:2]}) {numero[2:6]}-{numero[6:]}'
        else:
            numero_fmt = numero

        if codigo_pais and getattr(codigo_pais, 'ddi', None):
            return f'+{codigo_pais.ddi} {numero_fmt}'
        return numero_fmt

    @staticmethod
    def cep_formatado(cep):
        cep = Pre_Formatacao_Dos_Campos._somente_numeros(cep)
        if len(cep) != 8:
            return ''
        return f'{cep[:5]}-{cep[5:]}'

    @staticmethod
    def calcular_idade(data_nascimento):
        if not data_nascimento:
            return None

        hoje = date.today()
        idade = hoje.year - data_nascimento.year

        if (hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day):
            idade -= 1

        return idade