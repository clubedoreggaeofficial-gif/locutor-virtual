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

CIDADES_REGGAE = (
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
)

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
    musicas = list()
    try:
        base_url, _ = STREAM_URL.rsplit("/", 1)
        played_url = f"{base_url}/played.html"
        headers = {'User-Agent': 'Mozilla/5.0'}
        resp = requests.get(played_url, headers=headers, timeout=10)
        linhas = re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td>', resp.text)
        ignoradas = (
            "locucao", "maya", "fernando", "vinheta", "vns", "vh ",
            "sr -", "comercial", "vt ", "spot", "pgm "
        )
        for _, titulo in linhas:
            limpo = re.sub('<[^<]+?>', '', titulo).strip()
            if not limpo or any(p in limpo.lower() for p in ignoradas):
                continue
            if limpo not in musicas:
                musicas.append(limpo)
            if len(musicas) == 4:
                break
    except Exception as e:
        print(f"Erro played.html: {e}")

    if len(musicas) >= 4:
        m1, m2, m3, m4 = musicas
        return f"{m1}, {m2}, {m3} e {m4}", m1
    elif len(musicas) == 3:
        m1, m2, m3 = musicas
        return f"{m1}, {m2} e {m3}", m1
    elif len(musicas) == 2:
        m1, m2 = musicas
        return f"{m1} e {m2}", m1
    elif len(musicas) == 1:
        (m1,) = musicas
        return m1, m1
    return "essa seleção pesada de reggae", "Bob Marley"

def gerar_curiosidade_real(artista):
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Escreva apenas UMA frase curta, verdadeira e interessante de curiosidade musical "
            f"sobre o artista ou banda da música '{artista}', em português do Brasil, "
            f"com tom natural de locutor de rádio FM. Sem aspas, sem introduções e no máximo 22 palavras."
        )
        resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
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
        return falas.get("1"), "Fala 1 (Abertura)"
    escolha = random.choice(("2", "3", "4"))
    return falas.get(escolha), f"Fala {escolha}"
    def escolher_roteiro_fernando(agora):
        hora_str = formatar_hora_falada(agora)
    seq_musicas, primeira_musica = pegar_ultimas_4_musicas()
    c1, c2, c3 = random.sample(CIDADES_REGGAE, 3)
    cidades_str = f"{c1}, {c2} e {c3}"

    if (agora.hour == 16 and agora.minute >= 55) or (agora.hour == 17 and agora.minute <= 12):
        texto = (
            "Salve, salve galera do reggae! Cheguei! Você que estava aí com minha amiga Maya Roots e o Disco Reggae, né? "
            "A partir de agora entra no ar o programa Conexão Jamaica, tocando só o melhor da Jamaica comigo, "
            "DJ Fernando Rasta, no comando da sequência até as 7 horas da noite! Quero você coladinho comigo curtindo só as melhores pedras!"
        )
        return texto, "Bloco 1 (Abertura)"

    if agora.hour == 18 and agora.minute >= 40:
        texto = (
            f"Já de volta aqui no Conexão Jamaica, agora são {hora_str} e você conferiu aí: {seq_musicas}. "
            f"Galerinha, tudo que é bom dura pouco, né? Mas não desliga não, continua aí porque tá vindo aí meu parceiro "
            f"DJ Weldson Roots e o Circuito Reggae trazendo muitas pedras da hora pra você, lançamentos, as atuais e recordações, "
            f"além de muitas novidades no mundo do reggae! Então tchau, tchau, fique na paz dos Deuses do Reggae e até mais, beijo no coração, fui!"
        )
        return texto, "Bloco 8 (Encerramento)"

    bloco = random.choice(("2", "3", "4", "5", "6", "7"))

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
            f"{seq_musicas}. Agora são {hora_str} e ficaremos juntinhos até as 7 da noite, tocando só o melhor do ritmo da Jamaica pra você. "
            f"Participe junto com a gente através do nosso site: www ponto clube do reggae ponto com ponto br!"
        )
    else:
        texto = (
            f"Maravilha, já estamos de volta aqui no Conexão Jamaica! Você curtiu: {seq_musicas}. "
            f"E que sequência de pedras, hein! Me diz aí o que achou, demais, né! "
            f"Quero mandar um alô especial pra galera de {cidades_str}, e então vamos curtir mais uma sequência!"
        )

    return texto, f"Bloco {bloco}"

async def criar_audio_edge(texto, voz, arquivo_saida):
    communicate = edge_tts.Communicate(texto, voz)
    await communicate.save(arquivo_saida)

def criar_audio_gemini(texto, voz, arquivo_saida_wav):
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt_estilizado = f"Fale como um locutor de rádio FM brasileiro animado, carismático e natural:\n{texto}"
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=prompt_estilizado,
        config=types.GenerateContentConfig(
            response_modalities=("AUDIO",),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voz
                    )
                )
            )
        )
    )
    cand = next(iter(response.candidates))
    part = next(iter(cand.content.parts))
    pcm_data = part.inline_data.data
    with wave.open(arquivo_saida_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_data)

def sincronizar_ftp(arquivo_local, nome_final, limpar_tudo=False):
    ftp = ftplib.FTP()
    ftp.connect(FTP_HOST, 21, timeout=15)
    ftp.login(FTP_USER, FTP_PASS)
    ftp.set_pasv(True)
    ftp.cwd("locutor")
    for arq in ftp.nlst():
        if arq.endswith(".mp3") or arq.endswith(".wav"):
            try:
                ftp.delete(arq)
            except Exception:
                pass
    if not limpar_tudo and arquivo_local:
        _, ext = os.path.splitext(nome_final)
        temp_ftp = f"temp_upload{ext}"
        with open(arquivo_local, "rb") as f:
            ftp.storbinary(f"STOR {temp_ftp}", f)
        ftp.rename(temp_ftp, nome_final)
    ftp.quit()

@app.route("/")
def home():
    return "OK"

@app.route("/gerar")
def gerar_locucao():
    if not trava_gravacao.acquire(blocking=False):
        return "OK: Gravacao ja em andamento"
    try:
        fuso_brasilia = timezone(timedelta(hours=-3))
        agora = datetime.now(fuso_brasilia)
        dia_semana = agora.weekday()
        hora = agora.hour
        minuto = agora.minute

        if dia_semana <= 4:
            if (hora == 11 and minuto >= 50) or (12 <= hora <= 15) or (hora == 16 and minuto <= 54):
                roteiro, qual_fala = escolher_roteiro_maya(agora)
                arquivo_temp = "temp_maya.mp3"
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(criar_audio_edge(roteiro, "pt-BR-ThalitaNeural", arquivo_temp))
                loop.close()
                sincronizar_ftp(arquivo_temp, "maya_disco_reggae.mp3", limpar_tudo=False)
                if os.path.exists(arquivo_temp):
                    os.remove(arquivo_temp)
                return f"OK: Maya Roots ({qual_fala})"

            if (hora == 16 and minuto >= 55) or (17 <= hora <= 18):
                roteiro, qual_bloco = escolher_roteiro_fernando(agora)
                arquivo_temp = "temp_fernando.wav"
                criar_audio_gemini(roteiro, "Mako", arquivo_temp)
                sincronizar_ftp("temp_fernando.wav", "fernando_conexao_jamaica.wav", limpar_tudo=False)
                if os.path.exists(arquivo_temp):
                    os.remove(arquivo_temp)
                return f"OK: DJ Fernando Rasta ({qual_bloco})"

        sincronizar_ftp(None, None, limpar_tudo=True)
        return "OK: Fora do horario (Pasta limpa)"
    finally:
        trava_gravacao.release()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
