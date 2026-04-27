"""
PinBot Cozinha — App desktop para postar no Pinterest via Selenium
Login com Google — sessão salva para não precisar logar toda vez.
"""

import os
import sys
import json
import time
import random
import threading
import requests
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from PIL import Image, ImageTk
from io import BytesIO

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options


# ─────────────────────────────────────────────
# CONSTANTES
# ─────────────────────────────────────────────

ARQUIVO_HISTORICO = "historico_ofertas.json"
ARQUIVO_CONFIG    = "config.json"
PASTA_SESSAO      = os.path.abspath("pinterest_session")  # onde o Chrome salva login

PALAVRAS_COZINHA = [
    "air fryer", "fritadeira", "cafeteira", "liquidificador", "mixer",
    "processador", "panela", "frigideira", "wok", "escorredor",
    "organizador", "porta-tempero", "tempero", "suporte", "utensílio",
    "espátula", "concha", "pegador", "ralador", "fatiador",
    "cortador", "tábua", "bowl", "tigela", "pote", "hermético",
    "jarra", "garrafa", "coador", "chaleira", "bule", "torradeira",
    "sanduicheira", "espremedor", "batedeira", "multiprocessador",
    "termômetro", "balança", "dosador", "medidor", "forma", "assadeira"
]

TITULOS_CTA = [
    "Isso aqui vai mudar sua cozinha de vez 🍳",
    "Achei e precisei compartilhar com vocês ✨",
    "Cozinha mais prática começa com isso 👇",
    "Quem tem isso em casa não volta atrás 😍",
    "O segredo de uma cozinha organizada 🤍",
    "Isso aqui é um achado imperdível 🔥",
    "Menos bagunça, mais praticidade na cozinha",
    "Revoluciona sua rotina na cozinha ✅",
    "Praticidade que faz diferença todo dia 🏠",
    "Não consigo imaginar minha cozinha sem isso 💛",
]

DESCRICOES = [
    """{produto} é um daqueles itens que a gente não sabia que precisava — até ter. ✨

✔️ Facilita o dia a dia na cozinha
✔️ Economiza tempo e esforço
✔️ Qualidade comprovada por quem já comprou

🔗 Veja a oferta completa no link 👇""",

    """Se você ama cozinhar, precisa conhecer {produto}. 🍴

💡 Dica: os mais vendidos costumam esgotar rápido
✅ Aproveita enquanto tem disponibilidade
📦 Entrega rápida pela Magazine Luiza

👉 Clica no link para ver o preço atual:""",

    """Cozinha inteligente começa com as escolhas certas. {produto} é um exemplo disso. 🏠

🌟 Alta avaliação por quem já comprou
💸 Preço que cabe no bolso
🎁 Ótima ideia de presente também

Acessa o link para ver a oferta 👇""",
]

COR_BG      = "#1a1a2e"
COR_PAINEL  = "#16213e"
COR_CARD    = "#0f3460"
COR_ACCENT  = "#e94560"
COR_TEXTO   = "#eaeaea"
COR_VERDE   = "#4ecca3"
COR_AMARELO = "#f5a623"
FONTE       = "Segoe UI"

HEADERS_HTTP = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9",
}

# ─────────────────────────────────────────────
# DADOS
# ─────────────────────────────────────────────

def carregar_historico() -> list:
    if not os.path.exists(ARQUIVO_HISTORICO):
        return []
    try:
        with open(ARQUIVO_HISTORICO, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def salvar_historico(h: list):
    with open(ARQUIVO_HISTORICO, "w", encoding="utf-8") as f:
        json.dump(h, f, indent=2, ensure_ascii=False)

def ja_enviado(historico: list, link: str) -> bool:
    return any(i["link"] == link for i in historico)

def registrar(historico: list, produto: dict):
    historico.append({"link": produto["link"], "titulo": produto["titulo"],
                      "data": datetime.now().isoformat()})
    salvar_historico(historico)

def carregar_config() -> dict:
    if not os.path.exists(ARQUIVO_CONFIG):
        return {}
    try:
        with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def salvar_config(cfg: dict):
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

def sessao_existe() -> bool:
    """Verifica se já existe uma sessão salva do Pinterest."""
    # Aceita se a pasta existe e tem algum conteúdo (Cookies, Local State, etc)
    if not os.path.exists(PASTA_SESSAO):
        return False
    # Verifica qualquer um desses arquivos que o Chrome cria ao logar
    candidatos = [
        os.path.join(PASTA_SESSAO, "Default", "Cookies"),
        os.path.join(PASTA_SESSAO, "Default", "Preferences"),
        os.path.join(PASTA_SESSAO, "Local State"),
    ]
    return any(os.path.exists(c) for c in candidatos)

# ─────────────────────────────────────────────
# SCRAPING
# ─────────────────────────────────────────────

def calcular_score(titulo: str) -> int:
    score = 0
    t = titulo.lower()
    for p in PALAVRAS_COZINHA:
        if p in t:
            score += 70
            break
    for g in ["%", "off", "promoção", "oferta", "desconto"]:
        if g in t:
            score += 20
            break
    return score

def _criar_driver_magalu() -> webdriver.Chrome:
    """Driver sem sessão do Pinterest, só para scraping da Magalu."""
    opts = Options()
    opts.add_argument("--window-size=1280,900")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--lang=pt-BR")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--log-level=3")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    # Roda sem abrir janela visível
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=opts)
    return driver


def buscar_melhor_imagem(url: str, driver_externo=None) -> str | None:
    """Extrai a melhor imagem do produto usando Selenium."""
    fechar = False
    driver = driver_externo
    try:
        if driver is None:
            driver = _criar_driver_magalu()
            fechar = True
        driver.get(url)
        time.sleep(3)
        # og:image é sempre a melhor opção
        try:
            og = driver.execute_script(
                "return document.querySelector(\"meta[property='og:image']\")?.content"
            )
            if og and og.startswith("http"):
                return og
        except Exception:
            pass
        # Fallback: maior imagem visível
        imgs = driver.execute_script("""
            return Array.from(document.querySelectorAll('img'))
                .filter(i => i.naturalWidth > 200 && i.src.startsWith('http'))
                .sort((a,b) => b.naturalWidth - a.naturalWidth)
                .map(i => i.src);
        """)
        return imgs[0] if imgs else None
    except Exception:
        return None
    finally:
        if fechar and driver:
            driver.quit()


def buscar_produtos(loja_id: str, historico: list, log_fn=None) -> list:
    urls = [
        f"https://www.magazinevoce.com.br/{loja_id}/utilidades-domesticas/l/ud/?sortType=soldQuantity",
        f"https://www.magazinevoce.com.br/{loja_id}/eletroportateis/l/ep/?sortType=soldQuantity",
        f"https://www.magazinevoce.com.br/{loja_id}/cozinha/l/cz/?sortType=soldQuantity",
    ]
    produtos = []
    driver = _criar_driver_magalu()

    try:
        for url in urls:
            if log_fn:
                log_fn(f"🔍 Buscando: {url[:70]}...")
            try:
                driver.get(url)
                # Aguarda produtos carregarem (JS)
                time.sleep(4)

                # Scrolla para carregar lazy-load
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2)")
                time.sleep(2)

                html = driver.page_source
                soup = BeautifulSoup(html, "html.parser")

                for tag in soup.find_all("a", href=True):
                    href = tag["href"]
                    if "/p/" not in href:
                        continue

                    # Monta link com ID de afiliado
                    if href.startswith("http"):
                        full = href
                    else:
                        full = urljoin(f"https://www.magazinevoce.com.br/{loja_id}/", href)

                    # Garante que tem o ID da loja
                    if loja_id not in full:
                        full = full.replace("magazinevoce.com.br/",
                                            f"magazinevoce.com.br/{loja_id}/")

                    if ja_enviado(historico, full):
                        continue

                    # Prefere o alt da imagem (título limpo, sem preço/avaliação)
                    titulo = ""
                    img = tag.find("img")
                    if img:
                        titulo = img.get("alt", "").strip()
                    # Fallback: primeiro trecho de texto antes de números/R$
                    if len(titulo) < 10:
                        texto_raw = tag.get_text(" ", strip=True)
                        # Corta no primeiro padrão de preço ou avaliação
                        corte = re.split(r"R\$|[\d]+[,\.]\d{2}|\d+\s*\(", texto_raw)[0].strip()
                        titulo = corte if len(corte) >= 10 else texto_raw[:80]
                    if len(titulo) < 10:
                        continue

                    if not any(p in titulo.lower() for p in PALAVRAS_COZINHA):
                        continue

                    score = calcular_score(titulo)
                    if score < 40:
                        continue

                    # Tenta capturar imagem já da listagem (src ou data-src)
                    imagem_lista = None
                    if img:
                        imagem_lista = (img.get("src") or img.get("data-src") or
                                        img.get("data-srcset", "").split()[0] or None)
                        # Filtra placeholders tiny (base64 ou < 30 chars)
                        if imagem_lista and (imagem_lista.startswith("data:") or
                                             len(imagem_lista) < 30):
                            imagem_lista = None

                    produtos.append({"titulo": titulo, "link": full,
                                     "score": score, "imagem": imagem_lista})

            except Exception as e:
                if log_fn:
                    log_fn(f"⚠️ Erro em {url[:50]}: {e}")
    finally:
        driver.quit()

    vistos, unicos = set(), []
    for p in produtos:
        k = p["titulo"][:30].lower()
        if k not in vistos:
            vistos.add(k); unicos.append(p)

    unicos.sort(key=lambda x: x["score"], reverse=True)
    if log_fn:
        log_fn(f"✅ {len(unicos)} produtos encontrados")
    return unicos

# ─────────────────────────────────────────────
# COPYWRITING
# ─────────────────────────────────────────────

def gerar_titulo(titulo_produto: str) -> str:
    cta = random.choice(TITULOS_CTA)
    t = titulo_produto[:55] if len(titulo_produto) > 55 else titulo_produto
    return f"{t} | {cta}"

def gerar_descricao(titulo_produto: str) -> str:
    return random.choice(DESCRICOES).format(produto=titulo_produto)

# ─────────────────────────────────────────────
# SELENIUM — DRIVER COM SESSÃO PERSISTENTE
# ─────────────────────────────────────────────

def criar_driver(headless: bool = False) -> webdriver.Chrome:
    """
    Cria um driver Chrome que salva a sessão na pasta PASTA_SESSAO.
    Dessa forma o login com Google fica salvo entre execuções.
    """
    os.makedirs(PASTA_SESSAO, exist_ok=True)

    opts = Options()
    opts.add_argument(f"--user-data-dir={PASTA_SESSAO}")  # sessão persistente
    opts.add_argument("--profile-directory=Default")
    opts.add_argument("--window-size=1280,900")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--lang=pt-BR")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)

    if headless:
        opts.add_argument("--headless=new")

    driver = webdriver.Chrome(options=opts)

    # Esconde sinais de automação
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })

    return driver


def fazer_login_manual(log_fn=None) -> bool:
    """
    Abre o Chrome com o perfil persistente, aguarda o usuário fazer login
    com Google, salva a sessão e fecha o navegador.
    """
    def log(msg):
        if log_fn: log_fn(msg)
        print(msg)

    log("🌐 Abrindo Pinterest para login manual...")
    driver = criar_driver()
    wait = WebDriverWait(driver, 180)

    try:
        driver.get("https://www.pinterest.com/login/")
        time.sleep(2)

        # Se já estiver logado, ótimo
        if "login" not in driver.current_url:
            log("✅ Já estava logado! Sessão reutilizada.")
            time.sleep(1)
            return True

        log("👉 Faça login com sua conta Google no navegador que abriu.")
        log("⏳ Aguardando você completar o login... (até 3 minutos)")

        wait.until(lambda d: "login" not in d.current_url and
                              "pinterest.com" in d.current_url)

        log("✅ Login detectado! Sessão salva.")
        time.sleep(2)
        return True

    except Exception as e:
        log(f"❌ Timeout ou erro no login: {e}")
        return False
    finally:
        driver.quit()


def postar_pin_selenium(board_nome: str, titulo: str, descricao: str,
                        link: str, imagem_url: str, log_fn=None) -> bool:
    """
    Usa a sessão salva para abrir o criador de pins e publicar.
    Não faz login — assume que já está logado.
    """
    def log(msg):
        if log_fn: log_fn(msg)
        print(msg)

    # Baixa imagem
    try:
        r = requests.get(imagem_url, timeout=15)
        img_path = os.path.abspath("temp_pin_image.jpg")
        with open(img_path, "wb") as f:
            f.write(r.content)
    except Exception as e:
        log(f"❌ Erro ao baixar imagem: {e}")
        return False

    driver = None
    try:
        driver = criar_driver()
        wait = WebDriverWait(driver, 30)

        # Verifica se ainda está logado
        log("🔍 Verificando sessão...")
        driver.get("https://www.pinterest.com/")
        time.sleep(4)

        url_atual = driver.current_url.lower()
        if "login" in url_atual or "auth" in url_atual:
            log("⚠️ Sessão expirada. Feche o app, clique em '🔑 Fazer Login' e tente novamente.")
            return False

        log("✅ Sessão ativa!")

        # Abre criador de pins
        log("📌 Abrindo criador de pin...")
        driver.get("https://www.pinterest.com/pin-creation-tool/")
        time.sleep(3)

        # Upload da imagem
        log("🖼️ Fazendo upload da imagem...")
        try:
            input_file = wait.until(EC.presence_of_element_located(
                (By.CSS_SELECTOR, "input[type='file']")
            ))
            input_file.send_keys(img_path)
            time.sleep(4)
        except Exception:
            log("⚠️ Tentando método alternativo de upload...")
            inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            if inputs:
                inputs[-1].send_keys(img_path)
                time.sleep(4)

        # Título
        log("✏️ Preenchendo título...")
        try:
            campo_titulo = wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR,
                 "[data-test-id='pin-draft-title'] input, "
                 "input[placeholder*='ítulo'], input[placeholder*='itle']")
            ))
            campo_titulo.clear()
            campo_titulo.send_keys(titulo[:100])
            time.sleep(1)
        except Exception:
            log("⚠️ Campo título não encontrado, continuando...")

        # Descrição
        log("📝 Preenchendo descrição...")
        try:
            seletores_desc = [
                "[data-test-id='pin-draft-description'] textarea",
                "[data-test-id='pin-draft-description'] div[contenteditable]",
                "textarea[placeholder*='scrição']",
                "div[contenteditable][data-placeholder*='crição']",
            ]
            campo_desc = None
            for sel in seletores_desc:
                try:
                    campo_desc = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, sel)))
                    break
                except Exception:
                    continue
            if campo_desc:
                campo_desc.click()
                campo_desc.send_keys(descricao[:500])
                time.sleep(1)
        except Exception:
            log("⚠️ Campo descrição não encontrado, continuando...")

        # Link
        log("🔗 Adicionando link...")
        try:
            seletores_link = [
                "[data-test-id='pin-draft-link'] input",
                "input[placeholder*='estino']",
                "input[placeholder*='ink']",
            ]
            campo_link = None
            for sel in seletores_link:
                try:
                    campo_link = driver.find_element(By.CSS_SELECTOR, sel)
                    break
                except Exception:
                    continue
            if campo_link:
                campo_link.clear()
                campo_link.send_keys(link)
                time.sleep(1)
        except Exception:
            log("⚠️ Campo link não encontrado, continuando...")

        # Board
        log(f"📋 Selecionando board: {board_nome}...")
        try:
            btn_board = wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-test-id='board-dropdown-select-button']")
            ))
            btn_board.click()
            time.sleep(2)

            input_busca = driver.find_element(By.CSS_SELECTOR,
                "input[data-test-id='board-search-input'], "
                "input[placeholder*='earch'], input[placeholder*='uscar']"
            )
            input_busca.send_keys(board_nome)
            time.sleep(2)

            opcao = wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-test-id='board-row']")
            ))
            opcao.click()
            time.sleep(1)
        except Exception:
            log("⚠️ Seleção de board falhou — verifique o nome exato do board.")

        # Publicar
        log("🚀 Publicando pin...")
        try:
            btn_pub = wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR,
                 "[data-test-id='board-dropdown-save-button'], "
                 "button[data-test-id='pin-draft-save-button']")
            ))
            btn_pub.click()
            time.sleep(5)
        except Exception:
            botoes = driver.find_elements(By.TAG_NAME, "button")
            for b in botoes:
                texto = b.text.lower()
                if "publicar" in texto or "salvar" in texto or "save" in texto:
                    b.click()
                    time.sleep(5)
                    break

        log("✅ Pin publicado com sucesso!")
        time.sleep(2)
        return True

    except Exception as e:
        log(f"❌ Erro no Selenium: {e}")
        return False
    finally:
        if driver:
            driver.quit()
        if os.path.exists(img_path):
            os.remove(img_path)

# ─────────────────────────────────────────────
# INTERFACE GRÁFICA
# ─────────────────────────────────────────────

class PinBotApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("PinBot 🍳 Cozinha Inteligente")
        self.geometry("960x700")
        self.minsize(900, 620)
        self.configure(bg=COR_BG)
        self.resizable(True, True)

        self.config_data = carregar_config()
        self.historico   = carregar_historico()
        self.produtos    = []
        self.imagem_tk   = None

        self._build_ui()
        self._restaurar_config()
        self._atualizar_status_login()

    # ── LAYOUT ────────────────────────────────────────────────────────

    def _build_ui(self):
        # ─ Cabeçalho ─
        header = tk.Frame(self, bg=COR_ACCENT, height=52)
        header.pack(fill="x")
        tk.Label(header, text="🍳  PinBot Cozinha Inteligente",
                 font=(FONTE, 15, "bold"), bg=COR_ACCENT, fg="white",
                 padx=20).pack(side="left", pady=10)
        tk.Label(header, text=f"histórico: {len(self.historico)} pins",
                 font=(FONTE, 9), bg=COR_ACCENT, fg="#cccccc").pack(side="right", padx=20)

        corpo = tk.Frame(self, bg=COR_BG)
        corpo.pack(fill="both", expand=True, padx=14, pady=10)
        corpo.columnconfigure(1, weight=1)
        corpo.rowconfigure(2, weight=1)

        # ─── Coluna esquerda ──────────────────────────────────────
        col_esq = tk.Frame(corpo, bg=COR_PAINEL, width=230,
                           highlightbackground=COR_CARD, highlightthickness=1)
        col_esq.grid(row=0, column=0, rowspan=3, sticky="nsew", padx=(0,10))
        col_esq.pack_propagate(False)

        def label_cfg(master, texto):
            tk.Label(master, text=texto, font=(FONTE, 8), bg=COR_PAINEL,
                     fg="#aaaacc").pack(anchor="w", padx=14, pady=(10,0))

        def entry_cfg(master):
            e = tk.Entry(master, font=(FONTE, 10), bg=COR_CARD, fg=COR_TEXTO,
                         relief="flat", insertbackground=COR_TEXTO,
                         highlightthickness=1, highlightbackground="#334466")
            e.pack(fill="x", padx=12, pady=2)
            return e

        tk.Label(col_esq, text="⚙️  Configurações", font=(FONTE, 11, "bold"),
                 bg=COR_PAINEL, fg=COR_VERDE).pack(anchor="w", padx=14, pady=(14,2))

        label_cfg(col_esq, "ID da loja afiliada Magalu")
        self.ent_loja = entry_cfg(col_esq)

        label_cfg(col_esq, "Nome do board (exato)")
        self.ent_board = entry_cfg(col_esq)

        label_cfg(col_esq, "Máx. pins por sessão")
        self.spin_max = tk.Spinbox(col_esq, from_=1, to=10, width=4,
                                   font=(FONTE, 10), bg=COR_CARD, fg=COR_TEXTO,
                                   relief="flat", buttonbackground=COR_CARD)
        self.spin_max.pack(anchor="w", padx=14, pady=2)

        tk.Button(col_esq, text="💾  Salvar configurações",
                  font=(FONTE, 9, "bold"), bg=COR_CARD, fg=COR_VERDE,
                  relief="flat", cursor="hand2", pady=6,
                  command=self._salvar_config).pack(fill="x", padx=12, pady=(14,4))

        # ─ Separador login ─
        tk.Frame(col_esq, bg=COR_CARD, height=1).pack(fill="x", padx=12, pady=(10,4))
        tk.Label(col_esq, text="🔐  Pinterest", font=(FONTE, 10, "bold"),
                 bg=COR_PAINEL, fg=COR_AMARELO).pack(anchor="w", padx=14, pady=(6,2))

        # Badge de status do login
        self.lbl_login_status = tk.Label(col_esq, text="⬜ Verificando...",
                                          font=(FONTE, 8), bg=COR_PAINEL, fg="#888888")
        self.lbl_login_status.pack(anchor="w", padx=14, pady=(0,4))

        self.btn_login = tk.Button(col_esq, text="🔑  Fazer Login (Google)",
                                   font=(FONTE, 9, "bold"), bg=COR_AMARELO, fg=COR_BG,
                                   relief="flat", cursor="hand2", pady=7,
                                   command=self._login_thread)
        self.btn_login.pack(fill="x", padx=12, pady=2)

        tk.Button(col_esq, text="🚪  Deslogar / Trocar conta",
                  font=(FONTE, 8), bg=COR_CARD, fg="#cc8888",
                  relief="flat", cursor="hand2", pady=5,
                  command=self._deslogar).pack(fill="x", padx=12, pady=2)

        tk.Frame(col_esq, bg=COR_CARD, height=1).pack(fill="x", padx=12, pady=(8,4))

        tk.Button(col_esq, text="🗑️  Limpar histórico",
                  font=(FONTE, 9), bg=COR_CARD, fg=COR_AMARELO,
                  relief="flat", cursor="hand2", pady=5,
                  command=self._limpar_historico).pack(fill="x", padx=12, pady=2)

        # ─── Topo direita ────────────────────────────────────────
        topo = tk.Frame(corpo, bg=COR_BG)
        topo.grid(row=0, column=1, sticky="ew")

        tk.Button(topo, text="🔍  Buscar Produtos",
                  font=(FONTE, 11, "bold"), bg=COR_VERDE, fg=COR_BG,
                  relief="flat", cursor="hand2", padx=18, pady=8,
                  command=self._buscar_thread).pack(side="left")

        tk.Button(topo, text="🚀  Postar Selecionados",
                  font=(FONTE, 11, "bold"), bg=COR_ACCENT, fg="white",
                  relief="flat", cursor="hand2", padx=18, pady=8,
                  command=self._postar_thread).pack(side="left", padx=(10,0))

        self.lbl_status = tk.Label(topo, text="Aguardando...",
                                   font=(FONTE, 9), bg=COR_BG, fg="#8888aa")
        self.lbl_status.pack(side="right")

        # ─── Lista de produtos ────────────────────────────────────
        frame_lista = tk.Frame(corpo, bg=COR_PAINEL,
                               highlightbackground=COR_CARD, highlightthickness=1)
        frame_lista.grid(row=1, column=1, sticky="ew", pady=(8,0))

        tk.Label(frame_lista, text="Produtos encontrados  (clique para selecionar/deselecionar)",
                 font=(FONTE, 9), bg=COR_PAINEL, fg="#8888cc").pack(anchor="w", padx=10, pady=4)

        self.listbox = tk.Listbox(frame_lista, font=(FONTE, 9),
                                  bg=COR_CARD, fg=COR_TEXTO,
                                  selectbackground=COR_ACCENT,
                                  selectforeground="white",
                                  relief="flat", height=7,
                                  activestyle="none",
                                  selectmode=tk.EXTENDED)
        self.listbox.pack(fill="x", padx=8, pady=(0,8))
        self.listbox.bind("<<ListboxSelect>>", self._on_selecionar)

        # ─── Preview do pin ───────────────────────────────────────
        frame_preview = tk.Frame(corpo, bg=COR_PAINEL,
                                 highlightbackground=COR_CARD, highlightthickness=1)
        frame_preview.grid(row=2, column=1, sticky="nsew", pady=(8,0))
        frame_preview.columnconfigure(1, weight=1)
        frame_preview.rowconfigure(0, weight=1)

        self.lbl_img = tk.Label(frame_preview, bg=COR_CARD,
                                text="🖼️\nImagem\naparece\naqui",
                                fg="#556688", font=(FONTE, 9),
                                width=18, height=10, justify="center")
        self.lbl_img.grid(row=0, column=0, padx=10, pady=10, sticky="ns")

        txt_frame = tk.Frame(frame_preview, bg=COR_PAINEL)
        txt_frame.grid(row=0, column=1, sticky="nsew", padx=(0,10), pady=10)
        txt_frame.rowconfigure(1, weight=1)
        txt_frame.columnconfigure(0, weight=1)

        tk.Label(txt_frame, text="Título do Pin", font=(FONTE, 8),
                 bg=COR_PAINEL, fg="#8888aa").grid(row=0, column=0, sticky="w")
        self.ent_titulo_pin = tk.Entry(txt_frame, font=(FONTE, 10, "bold"),
                                       bg=COR_CARD, fg=COR_VERDE,
                                       relief="flat", insertbackground=COR_TEXTO)
        self.ent_titulo_pin.grid(row=1, column=0, sticky="ew", pady=(2,6))

        tk.Label(txt_frame, text="Descrição", font=(FONTE, 8),
                 bg=COR_PAINEL, fg="#8888aa").grid(row=2, column=0, sticky="w")
        self.txt_desc = tk.Text(txt_frame, font=(FONTE, 9),
                                bg=COR_CARD, fg=COR_TEXTO,
                                relief="flat", insertbackground=COR_TEXTO,
                                height=6, wrap="word")
        self.txt_desc.grid(row=3, column=0, sticky="nsew", pady=(2,6))

        tk.Label(txt_frame, text="Link afiliado", font=(FONTE, 8),
                 bg=COR_PAINEL, fg="#8888aa").grid(row=4, column=0, sticky="w")
        self.ent_link_pin = tk.Entry(txt_frame, font=(FONTE, 8),
                                     bg=COR_CARD, fg=COR_AMARELO,
                                     relief="flat", insertbackground=COR_TEXTO)
        self.ent_link_pin.grid(row=5, column=0, sticky="ew", pady=(2,0))

        # ─── Log ─────────────────────────────────────────────────
        self.log_box = scrolledtext.ScrolledText(
            self, font=("Consolas", 8), bg="#0a0a1a", fg=COR_VERDE,
            height=6, relief="flat", state="disabled"
        )
        self.log_box.pack(fill="x", padx=14, pady=(6,10))

    # ── HELPERS ───────────────────────────────────────────────────────

    def log(self, msg: str):
        self.log_box.configure(state="normal")
        hora = datetime.now().strftime("%H:%M:%S")
        self.log_box.insert(tk.END, f"[{hora}] {msg}\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def status(self, msg: str):
        self.lbl_status.configure(text=msg)

    def _atualizar_status_login(self):
        if sessao_existe():
            self.lbl_login_status.configure(text="🟢 Sessão salva — pronto para postar", fg=COR_VERDE)
            self.btn_login.configure(text="🔄  Refazer Login (Google)")
        else:
            self.lbl_login_status.configure(text="🔴 Sem sessão — faça login primeiro", fg=COR_ACCENT)
            self.btn_login.configure(text="🔑  Fazer Login (Google)")

    # ── CONFIG ────────────────────────────────────────────────────────

    def _restaurar_config(self):
        cfg = self.config_data
        self.ent_loja.insert(0, cfg.get("loja_id", "magazinecmaprodutos"))
        self.ent_board.insert(0, cfg.get("board", "Cozinha Inteligente"))
        self.spin_max.delete(0, tk.END)
        self.spin_max.insert(0, str(cfg.get("max_pins", 3)))

    def _salvar_config(self):
        cfg = {
            "loja_id":  self.ent_loja.get().strip(),
            "board":    self.ent_board.get().strip(),
            "max_pins": int(self.spin_max.get()),
        }
        salvar_config(cfg)
        self.config_data = cfg
        self.log("✅ Configurações salvas.")

    def _limpar_historico(self):
        if messagebox.askyesno("Confirmar", "Limpar todo o histórico de pins enviados?"):
            self.historico = []
            salvar_historico([])
            self.log("🗑️ Histórico limpo.")

    # ── LOGIN ─────────────────────────────────────────────────────────

    def _login_thread(self):
        threading.Thread(target=self._fazer_login, daemon=True).start()

    def _fazer_login(self):
        # Se já tem sessão, só confirma sem abrir navegador
        if sessao_existe():
            self.log("🟢 Sessão já existe — você já está logado!")
            self.log("   Use '🚀 Postar Selecionados' diretamente.")
            self.log("   Para trocar de conta, use '🚪 Deslogar' primeiro.")
            self._atualizar_status_login()
            return

        self.log("🔑 Abrindo Chrome para login...")
        self.status("Aguardando login...")
        self.btn_login.configure(state="disabled")

        sucesso = fazer_login_manual(log_fn=self.log)

        self.btn_login.configure(state="normal")
        self._atualizar_status_login()

        if sucesso:
            self.status("Login concluído ✅")
            messagebox.showinfo("Login OK",
                "Login realizado com sucesso!\n\n"
                "A sessão foi salva — nas próximas vezes\n"
                "o bot já vai estar logado automaticamente.")
        else:
            self.status("Login falhou ❌")

    def _deslogar(self):
        if not messagebox.askyesno("Deslogar",
                "Isso vai apagar a sessão salva.\n"
                "Você precisará fazer login novamente.\nConfirmar?"):
            return
        import shutil
        if os.path.exists(PASTA_SESSAO):
            shutil.rmtree(PASTA_SESSAO)
            self.log("🚪 Sessão removida.")
        self._atualizar_status_login()

    # ── BUSCAR ────────────────────────────────────────────────────────

    def _buscar_thread(self):
        threading.Thread(target=self._buscar, daemon=True).start()

    def _buscar(self):
        self.log("🔍 Iniciando busca de produtos...")
        self.status("Buscando...")
        loja = self.ent_loja.get().strip() or "magazinecmaprodutos"
        self.produtos = buscar_produtos(loja, self.historico, self.log)
        self.listbox.delete(0, tk.END)

        if not self.produtos:
            self.log("ℹ️ Nenhum produto novo encontrado.")
            self.status("Nenhum produto")
            return

        for p in self.produtos:
            self.listbox.insert(tk.END, f"  [{p['score']:3d}]  {p['titulo'][:75]}")

        self.status(f"{len(self.produtos)} produto(s) encontrado(s)")
        self.log(f"✅ {len(self.produtos)} produto(s) carregado(s). Clique para pré-visualizar.")

    # ── SELECIONAR ────────────────────────────────────────────────────

    def _on_selecionar(self, _event=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[-1]
        if idx >= len(self.produtos):
            return
        p = self.produtos[idx]

        self.ent_titulo_pin.delete(0, tk.END)
        self.ent_titulo_pin.insert(0, gerar_titulo(p["titulo"]))

        self.txt_desc.delete("1.0", tk.END)
        self.txt_desc.insert("1.0", gerar_descricao(p["titulo"]))

        self.ent_link_pin.delete(0, tk.END)
        self.ent_link_pin.insert(0, p["link"])

        threading.Thread(target=self._carregar_preview, args=(p,), daemon=True).start()

    def _carregar_preview(self, produto):
        # Usa imagem já capturada na listagem; só abre página se não tiver
        img_url = produto.get("imagem") or buscar_melhor_imagem(produto["link"])
        if not img_url:
            self.lbl_img.configure(text="❌\nSem imagem", image="")
            return
        try:
            r = requests.get(img_url, timeout=10)
            img = Image.open(BytesIO(r.content))
            img.thumbnail((140, 140))
            self.imagem_tk = ImageTk.PhotoImage(img)
            self.lbl_img.configure(image=self.imagem_tk, text="")
            produto["imagem"] = img_url
        except Exception as e:
            self.lbl_img.configure(text=f"⚠️\n{str(e)[:30]}", image="")

    # ── POSTAR ────────────────────────────────────────────────────────

    def _postar_thread(self):
        threading.Thread(target=self._postar, daemon=True).start()

    def _postar(self):
        if not sessao_existe():
            messagebox.showerror("Sem login",
                "Você ainda não fez login!\n\n"
                "Clique em '🔑 Fazer Login (Google)' primeiro.")
            return

        selecionados_idx = list(self.listbox.curselection())
        if not selecionados_idx:
            messagebox.showwarning("Atenção", "Selecione ao menos um produto na lista.")
            return

        board = self.ent_board.get().strip()
        if not board:
            messagebox.showerror("Erro", "Preencha o nome do board.")
            return

        max_pins = int(self.spin_max.get())
        publicados = 0

        for idx in selecionados_idx[:max_pins]:
            produto = self.produtos[idx]

            titulo_pin = self.ent_titulo_pin.get() if idx == selecionados_idx[-1] \
                         else gerar_titulo(produto["titulo"])
            desc_pin   = self.txt_desc.get("1.0", tk.END).strip() if idx == selecionados_idx[-1] \
                         else gerar_descricao(produto["titulo"])
            link_pin   = self.ent_link_pin.get() if idx == selecionados_idx[-1] \
                         else produto["link"]
            imagem_url = produto.get("imagem") or buscar_melhor_imagem(produto["link"])

            if not imagem_url:
                self.log(f"⚠️ Sem imagem para: {produto['titulo'][:50]} — pulando.")
                continue

            self.log(f"📌 Postando: {produto['titulo'][:55]}...")
            self.status("Postando via Selenium...")

            sucesso = postar_pin_selenium(
                board_nome=board,
                titulo=titulo_pin, descricao=desc_pin,
                link=link_pin, imagem_url=imagem_url,
                log_fn=self.log
            )

            if sucesso:
                registrar(self.historico, produto)
                publicados += 1
                self.listbox.itemconfig(idx, fg=COR_VERDE, bg="#0a2a1a")
            else:
                self.listbox.itemconfig(idx, fg=COR_ACCENT, bg="#2a0a0a")

            time.sleep(3)

        self.status(f"{publicados} pin(s) publicado(s) ✅")
        self.log(f"🏁 Sessão encerrada — {publicados} pin(s) publicado(s).")
        if publicados:
            messagebox.showinfo("Concluído", f"{publicados} pin(s) publicado(s) com sucesso!")


# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app = PinBotApp()
    app.mainloop()
