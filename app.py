import os
import re
import wave
import base64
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
trava = threading.Lock()

CIDADES = (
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
    "João Pessoa, na Paraíba",
)


def hora_falada(agora):
    h, m = agora.hour, agora.minute
    th = f"{h} horas" if h != 1 else "1 hora"
    if m == 0:
        return f"{th} em ponto"
    if m == 1:
        return f"{th} e 1 minuto"
    return f"{th} e {m} minutos"


def ultimas_4():
    lista = list()
    try:
        base, _ = STREAM_URL.rsplit("/", 1)
        r = requests.get(f"{base}/played.html", timeout=10)
        rows = re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td>", r.text)
        skip = ("locucao", "maya", "fernando", "vinheta", "vns", "vh ", "sr -", "comercial", "vt ", "spot", "pgm ")
        for _, tit in rows:
            limpo = re.sub("<[^<]+?>", "", tit).strip()
            if not limpo or any(p in limpo.lower() for p in skip):
                continue
            if limpo not in lista:
                lista.append(limpo)
            if len(lista) == 4:
                break
    except Exception as e:
        print(f"Erro played: {e}")
    if len(lista) >= 4:
        m1, m2, m3, m4 = lista
        return f"{m1}, {m2}, {m3} e {m4}", m1
    if len(lista) == 3:
        m1, m2, m3 = lista
        return f"{m1}, {m2} e {m3}", m1
    if len(lista) == 2:
        m1, m2 = lista
        return f"{m1} e {m2}", m1
    if len(lista) == 1:
        (m1,) = lista
        return m1, m1
    return "essa seleção pesada de reggae", "Bob Marley"


def curiosidade_real(artista):
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        p = f"Escreva apenas UMA frase curta e verdadeira de curiosidade musical sobre {artista}, em português do Brasil, tom de rádio FM, máximo 22 palavras."
        resp = client.models.generate_content(model="gemini-2.5-flash", contents=p)
        if resp.text.strip():
            return resp.text.strip().replace('"', "")
    except Exception as e:
        print(f"Erro Gemini texto: {e}")
    return "O reggae jamaicano foi declarado Patrimônio Cultural Imaterial da Humanidade pela UNESCO."


def roteiro_maya(agora):
    hs = hora_falada(agora)
    falas = {
        "1": f"Beleza, galera do reggae! Agora são {hs}. Sou Maya Roots e, a partir de agora, vamos juntinhos eu daqui e você daí, comandando o programa Disco Reggae que hoje está recheado de pedras pra você curtir! Participe junto com a gente através do nosso site: www ponto clube do reggae ponto com ponto br. E também no RádiosNet: na barra de pesquisa, é só digitar Rádio Clube do Reggae FM e clicar em cima do ícone para ouvir nossa programação! Então vamos lá iniciar nosso Disco Reggae de hoje, trazendo a primeira sequência de pedras!",
        "2": f"Eita maravilha! Já são {hs} e nossa primeira sequência de hoje veio com tudo, curtimos aí só pedras de responsa! E já aproveito para mandar um beijo especial a todos que estão ligadinhos com a gente em qualquer lugar do Brasil e do mundo. Abraçar a galera ligada no Conexão Jamaica lá em Teresina, no Piauí, e a galera de Pato Branco, no Paraná, cheiro da Maya Roots pra vocês! Então, vamos com o segundo bloco de hoje!",
        "3": f"Que maravilha, já estamos de volta aqui no Disco Reggae, agora são {hs}! E que sequência de pedras, hein? Me diz aí o que achou, demais, né! Eu achei top demais, só regaço de primeira! Aqui no Disco Reggae é assim, e se tiver Maya Roots no comando aí fica completo! Em breve estarei liberando o WhatsApp pra galera participar, fica ligado nas novidades que logo estarão disponíveis aí pra você, regueiro e regueira que está ligadinho com a gente. Mas vamos deixar de papo e vamos de pedras pra essa galera linda que está ouvindo nosso programa Disco Reggae!",
        "4": f"Opa! Já de volta aqui com o Disco Reggae na minha, na sua Rádio Clube do Reggae FM! Agora são {hs} e ficaremos juntinhos até as cinco da tarde, tocando só o melhor do ritmo da Jamaica pra você. E quero sua participação através do site da rádio: www ponto clube do reggae ponto com ponto br! Em breve também estará disponível no aplicativo para Android e iPhone. Mas é hora de reggae pra galera, né? Já falamos demais! Chegando mais cinco pedras e já estarei de volta!",
    }
    if (agora.hour == 11 and agora.minute >= 50) or (agora.hour == 12 and agora.minute <= 25):
        return falas.get("1"), "Abertura"
    esc = random.choice(("2", "3", "4"))
    return falas.get(esc), f"Fala {esc}"


def roteiro_fernando(agora):
    hs = hora_falada(agora)
    seq, primeira = ultimas_4()
    c1, c2, c3 = random.sample(CIDADES, 3)
    cid = f"{c1}, {c2} e {c3}"
    if (agora.hour == 16 and agora.minute >= 55) or (agora.hour == 17 and agora.minute <= 12):
        return "Salve, salve galera do reggae! Cheguei! Você que estava aí com minha amiga Maya Roots e o Disco Reggae, né? A partir de agora entra no ar o programa Conexão Jamaica, tocando só o melhor da Jamaica comigo, DJ Fernando Rasta, no comando da sequência até as 7 horas da noite! Quero você coladinho comigo curtindo só as melhores pedras!", "Bloco 1"
    if agora.hour == 18 and agora.minute >= 40:
        return f"Já de volta aqui no Conexão Jamaica, agora são {hs} e você conferiu aí: {seq}. Galerinha, tudo que é bom dura pouco, né? Mas não desliga não, continua aí porque tá vindo aí meu parceiro DJ Weldson Roots e o Circuito Reggae trazendo muitas pedras da hora pra você, lançamentos, as atuais e recordações, além de muitas novidades no mundo do reggae! Então tchau, tchau, fique na paz dos Deuses do Reggae e até mais, beijo no coração, fui!", "Bloco 8"
    b = random.choice(("2", "3", "4", "5", "6", "7"))
    if b == "2":
        return f"Opa! Já de volta aqui com o Conexão Jamaica na minha, na sua Rádio Clube do Reggae FM! E você conferiu aí só pedrada de responsa, hein: {seq}. Só regaço de primeira! Aqui no Conexão já quero agradecer a galera ligada com a gente, mandar um alô especial pra {cid}, e vamos de mais pedras pra galera!", "Bloco 2"
    if b == "3":
        return f"Já de volta aqui no Conexão Jamaica, agora são {hs} e você conferiu aí só regaço de primeira: {seq}, aqui na programação da Rádio Clube do Reggae FM! Só pedras 24 horas por dia, e não esquecendo que estamos também no RádiosNet, é só pesquisar por Rádio Clube do Reggae FM e conferir nossa programação! E aqui as pedras não param, vamos de pedras pra galera!", "Bloco 3"
    if b == "4":
        cur = curiosidade_real(primeira)
        return f"Legal demais essa sequência de pedras: {seq}. Agora são {hs}. E olha só que informação bacana: {cur} Que curiosidade legal, né? Mas é hora de reggae pra galera! Chegando mais cinco pedras e já estarei de volta aqui no Conexão Jamaica!", "Bloco 4"
    if b == "5":
        return f"Beleza galera, já de volta aqui no nosso Conexão Jamaica tocando só o melhor do ritmo da Jamaica pra você que curte a nossa programação em qualquer lugar do planeta reggae! Quero mandar um alô especial pra galera ligadinha aqui no Conexão Jamaica e agradecer pelo carinho da audiência, um forte abraço pra galera de {cid}, e vamos de mais pedras pra galera!", "Bloco 5"
    if b == "6":
        return f"Opa, já de volta com o Conexão Jamaica aqui na Rádio Clube do Reggae FM! Tocamos aí na sequência: {seq}. Agora são {hs} e ficaremos juntinhos até as 7 da noite, tocando só o melhor do ritmo da Jamaica pra você. Participe junto com a gente através do nosso site: www ponto clube do reggae ponto com ponto br!", "Bloco 6"
    return f"Maravilha, já estamos de volta aqui no Conexão Jamaica! Você curtiu: {seq}. E que sequência de pedras, hein! Me diz aí o que achou, demais, né! Quero mandar um alô especial pra galera de {cid}, e então vamos curtir mais uma sequência!", "Bloco 7"


async def audio_edge(texto, voz, saida):
    c = edge_tts.Communicate(texto, voz)
    await c.save(saida)


def audio_gemini(texto, voz, saida_wav):
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"Fale como um locutor de rádio FM brasileiro animado, carismático e natural:\n{texto}"
    interaction = client.interactions.create(
        model="gemini-3.8-flash-tts",
        input=prompt,
        response_modalities=["audio"],
        generation_config={"speech_config": {"voice_config": {"prebuilt_voice_config": {"voice_name": voz}}}}
    )
    audio_bytes = None
    for output in interaction.outputs:
        if output.type == "audio":
            audio_bytes = base64.b64decode(output.data)
            break
    if not audio_bytes:
        raise RuntimeError("Nenhum audio retornado pela Interactions API do Gemini")
    with wave.open(saida_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(audio_bytes)


def envia_ftp(local, final, limpar=False):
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
    if not limpar and local:
        _, ext = os.path.splitext(final)
        tmp = f"temp_upload{ext}"
        with open(local, "rb") as f:
            ftp.storbinary(f"STOR {tmp}", f)
        ftp.rename(tmp, final)
    ftp.quit()


@app.route("/")
def home():
    return "OK"


@app.route("/gerar")
def gerar():
    if not trava.acquire(blocking=False):
        return "OK: Em andamento"
    try:
        agora = datetime.now(timezone(timedelta(hours=-3)))
        dia, h, m = agora.weekday(), agora.hour, agora.minute
        if dia <= 4:
            if (h == 11 and m >= 50) or (12 <= h <= 15) or (h == 16 and m <= 54):
                txt, qual = roteiro_maya(agora)
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(audio_edge(txt, "pt-BR-ThalitaNeural", "maya.mp3"))
                loop.close()
                envia_ftp("maya.mp3", "maya_disco_reggae.mp3", False)
                if os.path.exists("maya.mp3"):
                    os.remove("maya.mp3")
                return f"OK: Maya Roots ({qual})"
            if (h == 16 and m >= 55) or (17 <= h <= 18):
                txt, qual = roteiro_fernando(agora)
                audio_gemini(txt, "Mako", "fernando.wav")
                envia_ftp("fernando.wav", "fernando_conexao_jamaica.wav", False)
                if os.path.exists("fernando.wav"):
                    os.remove("fernando.wav")
                return f"OK: DJ Fernando Rasta ({qual})"
        envia_ftp(None, None, True)
        return "OK: Fora do horario"
    finally:
        trava.release()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
