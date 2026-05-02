import os
import smtplib
import logging
import feedparser
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Configurar logs
os.makedirs(".tmp", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(".tmp/newsletter.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# Carregar variáveis de ambiente
load_dotenv()

# Configurações de API e Email
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD") # Senha de App do Gmail (ou outro provedor)
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER")

# Lista de Feeds RSS
FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://hnrss.org/newest?q=AI",
    "https://www.theverge.com/rss/index.xml"
]

def fetch_recent_news(feeds_urls):
    """Busca notícias das últimas 24 horas nos feeds especificados."""
    recent_news = []
    yesterday = datetime.now() - timedelta(days=1)
    
    for url in feeds_urls:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                # Tentar pegar a data de publicação
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                else:
                    pub_date = datetime.now() # Fallback se não tiver data
                
                # Filtrar pelas últimas 24h e palavras chave
                if pub_date >= yesterday:
                    title = entry.title
                    link = entry.link
                    summary = entry.summary if hasattr(entry, 'summary') else ''
                    
                    # Filtro simples para priorizar IA/Tecnologia se o feed for genérico
                    if "theverge" in url.lower():
                        keywords = ["ai", "artificial intelligence", "machine learning", "openai", "google", "apple", "tech"]
                        if not any(kw in title.lower() or kw in summary.lower() for kw in keywords):
                            continue
                            
                    recent_news.append({
                        "title": title,
                        "link": link,
                        "summary": summary,
                        "source": feed.feed.title if hasattr(feed.feed, 'title') else "Fonte Desconhecida"
                    })
        except Exception as e:
            logging.error(f"Erro ao buscar feed {url}: {e}")
            
    # Retorna as top 10 mais recentes/relevantes (simplificado)
    return recent_news[:10]

def translate_and_summarize(news_list):
    """Usa a API do Gemini para traduzir e resumir as notícias para PT-BR."""
    if not GEMINI_API_KEY:
        logging.warning("Chave da API do Gemini não encontrada. Retornando notícias no idioma original.")
        return news_list

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        translated_news = []
        
        for news in news_list:
            prompt = f"""
            Você é um curador de notícias de tecnologia.
            Traduza o título e faça um resumo em Português do Brasil (PT-BR) de 2 a 3 frases desta notícia.
            Seja direto e use um tom jornalístico e atrativo.
            
            Título Original: {news['title']}
            Conteúdo Original: {news['summary']}
            """
            
            response = client.models.generate_content(
                model='gemma-3-27b-it',
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                )
            )
            
            # Assumindo que a IA retorna algo no formato: Título: [Título] \n Resumo: [Resumo]
            # Vamos simplificar pegando apenas a string gerada e formatando.
            translated_content = response.text
            
            translated_news.append({
                "title": news['title'],
                "link": news['link'],
                "summary": translated_content,
                "source": news['source']
            })
            
        return translated_news
    except Exception as e:
        logging.error(f"Erro ao usar API de Tradução: {e}")
        return news_list

def generate_html_email(news_list):
    """Gera o HTML do e-mail estruturado."""
    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2 style="color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px;">📰 Sua Newsletter Diária de Tecnologia & IA</h2>
        <p>Aqui estão as principais atualizações das últimas 24 horas:</p>
    """
    
    for item in news_list:
        html += f"""
        <div style="margin-bottom: 25px; padding: 15px; background-color: #f9f9f9; border-radius: 8px;">
            <h3 style="margin-top: 0; color: #2980b9;">
                <a href="{item['link']}" style="color: #2980b9; text-decoration: none;">{item['title']}</a>
            </h3>
            <p style="font-size: 14px; margin-bottom: 10px;">{item['summary']}</p>
            <p style="font-size: 12px; color: #7f8c8d; font-style: italic;">Fonte: {item['source']}</p>
        </div>
        """
        
    html += """
        <hr style="border: none; border-top: 1px solid #eee; margin-top: 30px;" />
        <p style="font-size: 12px; color: #999; text-align: center;">Gerado automaticamente via IA.</p>
    </body>
    </html>
    """
    return html

def send_email(html_content):
    """Envia o e-mail usando SMTP."""
    if not all([EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER]):
        logging.warning("Credenciais de e-mail incompletas no .env. Salvando em .tmp/ para teste.")
        os.makedirs(".tmp", exist_ok=True)
        with open(".tmp/newsletter_preview.html", "w", encoding="utf-8") as f:
            f.write(html_content)
        logging.info("Preview salvo em .tmp/newsletter_preview.html")
        return

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"Tech & AI Newsletter - {datetime.now().strftime('%d/%m/%Y')}"
        msg['From'] = EMAIL_SENDER
        msg['To'] = EMAIL_RECEIVER

        part = MIMEText(html_content, 'html')
        msg.attach(part)

        # Configuração para Gmail (pode precisar de Senha de App)
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        logging.info(f"E-mail enviado com sucesso para {EMAIL_RECEIVER}!")
    except Exception as e:
        logging.error(f"Erro ao enviar e-mail: {e}")

def main():
    logging.info("Iniciando geração da newsletter...")
    news = fetch_recent_news(FEEDS)
    
    if not news:
        logging.info("Nenhuma notícia relevante encontrada hoje.")
        return
        
    logging.info(f"{len(news)} notícias encontradas. Iniciando tradução/sumarização...")
    translated_news = translate_and_summarize(news)
    
    logging.info("Gerando HTML...")
    html_content = generate_html_email(translated_news)
    
    logging.info("Enviando newsletter...")
    send_email(html_content)
    logging.info("Processo finalizado!")

if __name__ == "__main__":
    main()
