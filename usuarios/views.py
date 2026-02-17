from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.messages import constants
from django.contrib import auth
from django.contrib.auth import authenticate
from .models import Cliente
from django.urls import reverse
from django_q.tasks import async_task
from .models import Documentos

def cadastro(request):
    if request.method == 'GET':
        return render(request, 'cadastro.html')
    elif request.method == 'POST':
        username = request.POST.get('username')
        senha = request.POST.get('senha')
        confirmar_senha = request.POST.get('confimar_senha')

        if not senha == confirmar_senha:
            messages.add_message(request, messages.ERROR, 'As senhas não coincidem')
            return redirect('cadastro')
        
        if len(senha) < 6:
            messages.add_message(request, messages.ERROR, 'A senha deve conter no mínimo 6 caracteres')
            return redirect('cadastro')
        
        # Correção aqui: Verifica se o username já está em uso
        if User.objects.filter(username=username).exists():
            messages.add_message(request, messages.ERROR, 'Usuário já existe')
            return redirect('cadastro')
        
        user = User.objects.create_user(username=username, password=senha)
        user.save()
        messages.add_message(request, messages.SUCCESS, 'Usuário criado com sucesso')
        return redirect('login')

def login(request):
    if request.method == 'GET':
        return render(request, 'login.html')
    elif request.method == 'POST':
        username = request.POST.get('username')
        senha = request.POST.get('senha')
        user = authenticate(username=username, password=senha)

        if user is not None:
            auth.login(request, user)
            return redirect('clientes') # Nome correto definido no seu urls.py
        else:
            messages.add_message(request, constants.ERROR, 'Usuário ou senha inválidos')
            return redirect('login')

def clients(request):
    if request.method == 'GET':
        clientes = Cliente.objects.filter(user=request.user)
        return render(request, 'clients.html', {'clientes': clientes})
    elif request.method == 'POST':
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        tipo = request.POST.get('tipo')
        status = request.POST.get('status') == 'on'

        cliente = Cliente.objects.create(
            nome=nome, email=email, tipo=tipo, status=status, user=request.user
        )
        messages.add_message(request, constants.SUCCESS, 'Cliente cadastrado com sucesso')
        return redirect('clientes') # Nome correto definido no seu urls.py
    
def client_detail(request, client_id):
    cliente = Cliente.objects.get(id=client_id)
    if request.method == 'GET':
        documents = Documentos.objects.filter(cliente=cliente)
        return render(request, 'client_detail.html', {'cliente': cliente, 'documents': documents})
    elif request.method == 'POST':
        tipo = request.POST.get('tipo')
        documento = request.FILES.get('documento')
        data = request.POST.get('data')

        document = Documentos.objects.create(
            cliente=cliente, 
            tipo=tipo, 
            arquivo=documento, 
            data_upload=data # Garanta que esse campo no model aceite nulo ou tenha auto_now_add
        )
        document.save()

        # 2. ESTA LINHA É A QUE FAZ O QCLUSTER TRABALHAR:
        # Ela envia o ID do documento para ser processado pela sua tarefa de IA
        async_task('ia.tasks.ocr_and_markdown_file', document.id)

        messages.add_message(request, constants.SUCCESS, 'Documento enviado para análise!')
        return redirect(reverse('client_detail', kwargs={'client_id': cliente.id}))