from django.db import models
from django.contrib.auth.models import User
from martor.models import MartorField

class Cliente(models.Model):
    TIPO_CHOICES = (
        ('PF', 'Pessoa Física'),
        ('PJ', 'Pessoa Jurídica'),
    )
    nome = models.CharField(max_length=255)
    email = models.EmailField(max_length=255)
    tipo = models.CharField(max_length=2, choices=TIPO_CHOICES)
    status = models.BooleanField(default=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.nome
    

class Documentos(models.Model):
    TIPO_CHOICES = [
        ('C', 'Contrato'),
        ('P', 'Petição'),
        ('CONT', 'Contestação'),
        ('R', 'Recursos'),
        ('O', 'Outro'),
    ]
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=255, choices=TIPO_CHOICES, default='O')
    arquivo = models.FileField(upload_to='documentos/')
    data_upload = models.DateTimeField(auto_now_add=True)
    content = MartorField()

    def __str__(self):
        return self.tipo
    

class Dados_Empresa(models.Model):
    dados = models.TextField()
    data_criação = models.DateTimeField(auto_now_add=True)
    data_atualização = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f'Dados da Empresa - {self.data_criação.strftime('%d/%m/%Y')}'
