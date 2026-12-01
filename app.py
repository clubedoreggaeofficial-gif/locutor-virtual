import os
import re
import wave
import random
import asyncio
import ftplib
import threading
import requests
import edge_tts
from google import genai
from google.genai import types
from datetime import datetime, timezone, timedelta
from flask import Flask

app = Flask(__name__)

STREAM_URL = os.environ.get("STREAM_URL")
FTP_HOST = os.environ.get("FTP_HOST")
FTP_USER = os.environ.get("FTP_USER")
FTP_PASS = os.environ.get("FTP_PASS")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

trava_gravacao = threading.Lock()

CIDADES_REGGAE = [
    "São Luís, no Maranhão",
    "Salvador, na Bahia",
    "Teresina, no Piauí",
    "Fortaleza, no Ceará",
    "Recife, em Pernambuco",
    "Belém, no Pará",
    "Pato Branco, no Paraná",
    "Chapecó, em Santa Catarina",
    "Florianópolis, em Santa Catarina",
    "Manaus, no Amazonas",
    "Rio de Janeiro",
    "São Paulo",
    "Brasília, no Distrito Federal",
    "Maceió, em Alagoas",
    "João Pessoa, na Paraíba"
]

def formatar_hora_falada(agora):
    h = agora.hour
    m = agora.minute
    texto_hora = f"{h} horas" if h != 1 else "1 hora"
    if m == 0:
        return f"{texto_hora} em ponto"
    elif m == 1:
        return f"{texto_hora} e 1 minuto"
    else:
        return f"{texto_hora} e {m} minutos"

def pegar_ultimas_4_musicas():
    musicas = []
    try:
        base_url = STREAM_URL.rsplit("/", 1)[0]
        played_url = f"{base_url}/played.html"
        headers = {'User-Agent': 'Mozilla/5.0'}
        resp = requests.get(played_url, headers=headers, timeout=10)
        
        linhas = re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td>', resp.text)
        palavras_ignoradas = [
            "locucao", "maya", "fernando", "vinheta", "vns", "vh ",
            "sr -", "comercial", "vt ", "spot", "pgm "
        ]
        
        for _, titulo in linhas:
            titulo_limpo = re.sub('<[^<]+?>', '', titulo).strip()
            titulo_minusculo = titulo_limpo.lower()
            
            if not titulo_limpo or any(p in titulo_minusculo for p in palavras_ignoradas):
                continue
                
            if titulo_limpo not in musicas:
                musicas.append(titulo_limpo)
            if len(musicas) == 4:
                break
    except Exception as e:
        print(f"Erro ao ler played.html: {e}")

    if len(musicas) >= 4:
        texto_lista = f"{musicas[0]}, {musicas[1]}, {musicas[2]} e {musicas[3]}"
    elif len(musicas) == 3:
        texto_lista = f"{musicas[0]}, {musicas[1]} e {musicas[2]}"
    elif len(musicas) == 2:
        texto_lista = f"{musicas[0]} e {musicas[1]}"
    elif len(musicas) == 1:
        texto_lista = musicas[0]
    else:
        texto_lista = "essa seleção pesada de reggae"
        musicas = ["Bob Marley"]

    return texto_lista, musicas[0]

def gerar_curiosidade_real(artista_ou_musica):
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Escreva apenas UMA frase curta, verdadeira e interessante de curiosidade musical "
            f"sobre o artista ou banda da música '{artista_ou_musica}', em português do Brasil, "
            f"com tom natural de locutor de rádio FM. Sem aspas, sem introduções e no máximo 22 palavras."
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        texto = resp.text.strip().replace('"', '')
        if texto:
            return texto
    except Exception as e:
        print(f"Erro curiosidade Gemini: {e}")
    return "O reggae jamaicano foi declarado Patrimônio Cultural Imaterial da Humanidade pela UNESCO."

def escolher_roteiro_maya(agora):
    hora_str = formatar_hora_falada(agora)
    falas = {
        "1": (
            f"Beleza, galera do reggae! Agora são {hora_str}. Sou Maya Roots e, a partir de agora, "
            f"vamos juntinhos eu daqui e você daí, comandando o programa Disco Reggae que hoje está recheado de pedras pra você curtir! "
            f"Participe junto com a gente através do nosso site: www ponto clube do reggae ponto com ponto br. "
            f"E também no RádiosNet: na barra de pesquisa, é só digitar Rádio Clube do Reggae FM e clicar em cima do ícone para ouvir nossa programação! "
            f"Então vamos lá iniciar nosso Disco Reggae de hoje, trazendo a primeira sequência de pedras!"
        ),
        "2": (
            f"Eita maravilha! Já são {hora_str} e nossa primeira sequência de hoje veio com tudo, curtimos aí só pedras de responsa! "
            f"E já aproveito para mandar um beijo especial a todos que estão ligadinhos com a gente em qualquer lugar do Brasil e do mundo. "
            f"Abraçar a galera ligada no Conexão Jamaica lá em Teresina, no Piauí, e a galera de Pato Branco, no Paraná, cheiro da Maya Roots pra vocês! "
            f"Então, vamos com o segundo bloco de hoje!"
        ),
        "3": (
            f"Que maravilha, já estamos de volta aqui no Disco Reggae, agora são {hora_str}! "
            f"E que sequência de pedras, hein? Me diz aí o que achou, demais, né! "
            f"Eu achei top demais, só regaço de primeira! Aqui no Disco Reggae é assim, e se tiver Maya Roots no comando aí fica completo! "
            f"Em breve estarei liberando o WhatsApp pra galera participar, fica ligado nas novidades que logo estarão disponíveis aí pra você, regueiro e regueira que está ligadinho com a gente. "
            f"Mas vamos deixar de papo e vamos de pedras pra essa galera linda que está ouvindo nosso programa Disco Reggae!"
        ),
        "4": (
            f"Opa! Já de volta aqui com o Disco Reggae na minha, na sua Rádio Clube do Reggae FM! "
            f"Agora são {hora_str} e ficaremos juntinhos até as cinco da tarde, tocando só o melhor do ritmo da Jamaica pra você. "
            f"E quero sua participação através do site da rádio: www ponto clube do reggae ponto com ponto br! "
            f"Em breve também estará disponível no aplicativo para Android e iPhone. "
            f"Mas é hora de reggae pra galera, né? Já falamos demais! Chegando mais cinco pedras e já estarei de volta!"
        )
    }

    if (agora.hour == 11 and agora.minute >= 50) or (agora.hour == 12 and agora.minute <= 25):
        return falas["1"], "Fala 1 (Abertura)"
    escolha = random.choice(["2", "3", "4"])
    return falas[escolha], f"Fala {escolha}"

def escolher_roteiro_fernando(agora):
    hora_str = formatar_hora_falada(agora)
    seq_musicas, primeira_musica = pegar_ultimas_4_musicas()
    cidades = random.sample(CIDADES_REGGAE, 3)
    cidades_str = f"{cidades[0]}, {cidades[1]} e {cidades[2]}"

    # Bloco 1: Abertura (16h55 às 17h12)
    if (agora.hour == 16 and agora.minute >= 55) or (agora.hour == 17 and agora.minute <= 12):
        texto = (
            "Salve, salve galera do reggae! Cheguei! Você que estava aí com minha amiga Maya Roots e o Disco Reggae, né? "
            "A partir de agora entra no ar o programa Conexão Jamaica, tocando só o melhor da Jamaica comigo, "
            "DJ Fernando Rasta, no comando da sequência até as 7 horas da noite! Quero você coladinho comigo curtindo só as melhores pedras!"
        )
        return texto, "Bloco 1 (Abertura)"

    # Bloco 8: Encerramento passando para DJ Weldson Roots (18h40 às 18h59)
    if agora.hour == 18 and agora.minute >= 40:
        texto = (
            f"Já de volta aqui no Conexão Jamaica, agora são {hora_str} e você conferiu aí: {seq_musicas}. "
            f"Galerinha, tudo que é bom dura pouco, né? Mas não desliga não, continua aí porque tá vindo aí meu parceiro "
            f"DJ Weldson Roots e o Circuito Reggae trazendo muitas pedras da hora pra você, lançamentos, as atuais e recordações, "
            f"além de muitas novidades no mundo do reggae! Então tchau, tchau, fique na paz dos Deuses do Reggae e até mais, beijo no coração, fui!"
        )
        return texto, "Bloco 8 (Encerramento)"

    # Blocos 2 a 7 (Meio do programa: 17h13 às 18h39)
    bloco = random.choice(["2", "3", "4", "5", "6", "7"])

    if bloco == "2":
        texto = (
            f"Opa! Já de volta aqui com o Conexão Jamaica na minha, na sua Rádio Clube do Reggae FM! "
            f"E você conferiu aí só pedrada de responsa, hein: {seq_musicas}. Só regaço de primeira! "
            f"Aqui no Conexão já quero agradecer a galera ligada com a gente, mandar um alô especial pra {cidades_str}, "
            f"e vamos de mais pedras pra galera!"
        )
    elif bloco == "3":
        texto = (
            f"Já de volta aqui no Conexão Jamaica, agora são {hora_str} e você conferiu aí só regaço de primeira: "
            f"{seq_musicas}, aqui na programação da Rádio Clube do Reggae FM! Só pedras 24 horas por dia, "
            f"e não esquecendo que estamos também no RádiosNet, é só pesquisar por Rádio Clube do Reggae FM e conferir nossa programação! "
            f"E aqui as pedras não param, vamos de pedras pra galera!"
        )
    elif bloco == "4":
        curiosidade = gerar_curiosidade_real(primeira_musica)
        texto = (
            f"Legal demais essa sequência de pedras: {seq_musicas}. Agora são {hora_str}. "
            f"E olha só que informação bacana: {curiosidade} Que curiosidade legal, né? "
            f"Mas é hora de reggae pra galera! Chegando mais cinco pedras e já estarei de volta aqui no Conexão Jamaica!"
        )
    elif bloco == "5":
        texto = (
            f"Beleza galera, já de volta aqui no nosso Conexão Jamaica tocando só o melhor do ritmo da Jamaica "
            f"pra você que curte a nossa programação em qualquer lugar do planeta reggae! "
            f"Quero mandar um alô especial pra galera ligadinha aqui no Conexão Jamaica e agradecer pelo carinho da audiência, "
            f"um forte abraço pra galera de {cidades_str}, e vamos de mais pedras pra galera!"
        )
    elif bloco == "6":
        texto = (
            f"Opa, já de volta com o Conexão Jamaica aqui na Rádio Clube do Reggae FM! Tocamos aí na sequência: "
