from usuarios.models import Documentos
from django.shortcuts import get_object_or_404
from .agents import JuriAI
from docling.document_converter import DocumentConverter

def ocr_and_markdown_file(instance_id):
    

    documentos = get_object_or_404(Documentos, id=instance_id)

    converter = DocumentConverter()
    result = converter.convert(documentos.arquivo.path)
    doc = result.document
    texto = doc.export_to_markdown()

    documentos.content = texto
    documentos.save()
    

def rag_documentos(instance_id):
    documentos = get_object_or_404(Documentos, id=instance_id)
    JuriAI.knowledge.insert(
        name=documentos.arquivo.name,
        text_content=documentos.content,
        metadata={
            "cliente_id": documentos.cliente.id,
            "name": documentos.arquivo.name,
        },
    )


def rag_dados_empresa(instance_id):



    ...


def processar_documento(instance_id):
    # Primeiro faz o OCR para extrair o texto
    ocr_and_markdown_file(instance_id)
    # Depois insere no banco de dados da IA (RAG)
    rag_documentos(instance_id)