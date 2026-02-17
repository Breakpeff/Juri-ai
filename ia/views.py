from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from usuarios.models import Cliente
from django.http import JsonResponse
from .models import Pergunta
from django.shortcuts import get_object_or_404
from .agents import JuriAI
from typing import Iterator
from agno.agent import RunOutputEvent, RunEvent
from django.http import StreamingHttpResponse
from .models import ContextRag
from .models import AnaliseJurisprudencia
from usuarios.models import Documentos
from ia.agente_langchain import JurisprudenciaAI
from django.contrib import messages
from django.contrib.messages import constants
from django.shortcuts import redirect
import time

@csrf_exempt
def chat(request, id):
    cliente = Cliente.objects.get(id=id)
    if request.method == 'GET':
        return render(request, 'chat.html', {'cliente': cliente})
    elif request.method == 'POST':
        pergunta = request.POST.get('pergunta')
        pergunta_model = Pergunta(pergunta=pergunta, cliente=cliente)
        pergunta_model.save()
        return JsonResponse({'id': pergunta_model.id})
    

@csrf_exempt
def stream_resposta(request):
    id_pergunta = request.POST.get('id_pergunta')

    pergunta = get_object_or_404(Pergunta, id=id_pergunta)

    def gerar_resposta():
        
        agent = JuriAI.build_agent(knowledge_filters={'cliente_id': pergunta.cliente.id})
        
        stream: Iterator[RunOutputEvent] = agent.run(pergunta.pergunta, stream=True, stream_events=True)
        for chunk in stream:
            if chunk.event == RunEvent.run_content:
                yield str(chunk.content)

    response = StreamingHttpResponse(
        gerar_resposta(),
        content_type='text/plain; charset=utf-8'
    )
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    
    return response


def ver_referencias(request, id):
    pergunta = get_object_or_404(Pergunta, id=id)
    contextos = ContextRag.objects.filter(pergunta=pergunta)
    return render(request, 'ver_referencias.html', {
        'pergunta': pergunta,
        'contextos': contextos
    })

def analise_jurisprudencia(request, id):
    documento = get_object_or_404(Documentos, id=id)
    analise = AnaliseJurisprudencia.objects.filter(documento=documento).first()
    return render(request, 'analise_jurisprudencia.html', {
        'documento': documento,
        'analise': analise
    })

def processar_analise(request, id):
    if request.method != 'POST':
        messages.add_message(request, constants.ERROR, 'Método não permitido.')
        return redirect('analise_jurisprudencia', id=id)
    
    try:
        documento = get_object_or_404(Documentos, id=id)
        start_time = time.time()
        
        agent = JurisprudenciaAI()
        response = agent.run(documento.content)
        
        processing_time = int(time.time() - start_time)
        
        indice = response.indice_risco
        if indice <= 30:
            classificacao = "Baixo"
        elif indice <= 60:
            classificacao = "Médio"
        elif indice <= 80:
            classificacao = "Alto"
        else:
            classificacao = "Crítico"
        
        analise, created = AnaliseJurisprudencia.objects.update_or_create(
            documento=documento,
            defaults={
                'indice_risco': indice,
                'classificacao': classificacao,
                'erros_coerencia': response.erros_coerencia,
                'riscos_juridicos': response.riscos_juridicos,
                'problemas_formatacao': response.problemas_formatacao,
                'red_flags': response.red_flags,
                'tempo_processamento': processing_time
            }
        )
        
        if created:
            messages.add_message(request, constants.SUCCESS, 'Análise realizada e salva com sucesso!')
        else:
            messages.add_message(request, constants.SUCCESS, 'Análise atualizada com sucesso!')
        
        return redirect('analise_jurisprudencia', id=id)
    except Exception as e:
        messages.add_message(request, constants.ERROR, f'Erro ao processar análise: {str(e)}')
        return redirect('analise_jurisprudencia', id=id)
    

import json
from usuarios.wrapper_evolutionapi import SendMessage
from agno.agent import RunOutput
from .agents import SecretariaAI
from django.http import HttpResponse

@csrf_exempt
@csrf_exempt
def webhook_whatsapp(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            event = data.get('event')

            # 1. Filtra apenas para mensagens recebidas
            if event == 'messages.upsert':
                msg_data = data.get('data')
                
                # 2. Usa navegação segura para pegar o telefone
                if msg_data:
                    key = msg_data.get('key', {})
                    remote_jid = key.get('remoteJid', '')
                    
                    if remote_jid:
                        phone = remote_jid.split('@')[0]
                        # Pega o texto da mensagem
                        message_text = msg_data.get('message', {}).get('conversation', '')
                        
                        print(f"✅ Mensagem de {phone}: {message_text}")
                        # Chame aqui sua função de IA...
            
            else:
                print(f"ℹ️ Evento ignorado: {event}")

            return JsonResponse({"status": "success"}, status=200)

        except Exception as e:
            print(f"❌ Erro: {e}")
            return JsonResponse({"status": "error"}, status=500)

    return HttpResponse(status=405)
