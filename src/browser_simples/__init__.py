#!python3
# coding: utf-8

import os
import time
import inspect
import pathlib
from contextlib import contextmanager

from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC


__all__ = ['abrir_navegador']

class BrowserSimples(webdriver.Chrome):
    def __init__(self, headless=False):
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized") # Inicia o navegador maximizado
        chrome_options.add_argument("--disable-extensions") # Desabilita extensões
        chrome_options.add_argument("--disable-notifications") # Desabilita notificações
        chrome_options.add_argument("--disable-popup-blocking") # Desabilita bloqueador de pop-ups
        chrome_options.add_argument("--disable-infobars") # Desabilita a barra de informações "Chrome is being controlled by automated test software"
        chrome_options.add_argument("--log-level=3") # Reduz o nível de log do ChromeDriver
        chrome_options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"]) # Remove logs desnecessários
        chrome_options.add_experimental_option("useAutomationExtension", False) # Desabilita a extensão de automação

        if headless:
            chrome_options.add_argument("--headless=new") # Modo headless

        # Define o diretório de download padrão
        self.download_dir = pathlib.Path(os.path.join(os.path.expanduser("~"), "Downloads")) 
        self.download_dir.mkdir(exist_ok=True)
        chrome_options.add_experimental_option(
            "prefs", {
            "download.default_directory": str(self.download_dir),
            "download.prompt_for_download": False,
            "plugins.always_open_pdf_externally": True
        })

        service = Service(log_path=os.devnull) # Redireciona logs do ChromeDriver para o "nulo"
        super().__init__(service=service, options=chrome_options) # Inicializa o WebDriver do Chrome

        # Evita detecção de sites para navegador automatizado
        self.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"})

    @classmethod
    @contextmanager
    def abrir_navegador(cls, headless=False):
        # Context manager para abrir e garantir o fechamento do navegador
        driver = cls(headless=headless)
        try:
            yield driver
        finally:
            driver.quit()
    
    def ir_para(self, url):
        self.get(url) # Navega para a url especificada por parâmetro.
        WebDriverWait(self, 60).until(lambda d: d.execute_script("return document.readyState") == "complete") # Espera a página carregar completamente.
    
    def voltar(self):
        self.execute_script("window.history.go(-1)") # Volta para a página anterior.
      
    def ir_para_aba(self, handle):
        # Muda o foco para a aba com o handle especificado.
        self.switch_to.window(handle) 
        self.execute_script("window.focus();")

    def fechar_aba(self, handle):
        # Fecha a aba com o handle especificado.
        self.ir_para_aba(handle)
        self.close()

    def pegar_handle_da_aba_atual(self):
        # Retorna o handle da aba atual.
        return self.current_window_handle

    def esperar_requisicoes_da_pagina(self, timeout=60):
        # Espera até que a página tenha carregado completamente.
        page_is_loading = lambda: self.execute_script("return document.readyState") == "complete" #
        self.esperar(page_is_loading, timeout=60)
    
    def abrir_link_em_nova_aba(self, link):
        self.execute_script(f"window.open('{link}', '_blank');")

    @contextmanager
    def abrir_e_ir_pra_nova_aba(self, fcn):
        handle_aba_original = self.pegar_handle_da_aba_atual() # Pega o handle da aba atual.

        set_de_handles_antes = set(self.window_handles) # Pega o set de handles antes de abrir a nova aba.

        converter_pra_funcao_de_driver(fcn)(self) # Executa a função que abre a nova aba.

        set_de_handles_depois = set(self.window_handles) # Pega o set de handles depois de abrir a nova aba.
        
        novo = list(set_de_handles_depois - set_de_handles_antes) # Pega o handle da nova aba.
        try:
            handle_nova_aba = novo[0] # Pega o handle da nova aba.
        except:
            raise Exception('A ação "fcn" não abriu uma nova aba') # Se não abriu, lança uma exceção.

        self.ir_para_aba(handle_nova_aba) # Vai para a nova aba.
        yield # Permite executar ações na nova aba.
        self.fechar_aba(handle_nova_aba) # Fecha a nova aba.
        self.ir_para_aba(handle_aba_original) # Volta para a aba original.

    @contextmanager
    def no_iframe(self, xpath):
        def ir_para_o_iframe(xpath):
            iframe = self.mapear_elemento(xpath, timeout=1)
            self.switch_to_frame(iframe)
            return iframe

        try:
            self._iframe_stack = self._iframe_stack
        except:
            self._iframe_stack = []

        self._iframe_stack.append(xpath)
        ret = ir_para_o_iframe(xpath)
        try:
            yield ret
        finally:
            self._iframe_stack.pop(-1)
            if self._iframe_stack:
                self.switch_to.default_content()
                ir_para_o_iframe(self._iframe_stack[-1])
            else:
                self.switch_to.default_content()

    def mapear_alert(self, timeout=3):
        return WebDriverWait(self, timeout).until(EC.alert_is_present())

class ElementToBeClickable:
    # Condição personalizada para verificar se um elemento está clicável.
    def __init__(self, element):
        self.element = element

    def __call__(self, driver):
        # Retorna True se o elemento estiver habilitado e visível.
        return self.element if self.element.is_enabled() and self.element.is_displayed() else False

class LocatorParser:
    # Classe auxiliar para parsear localizadores de elementos.
    def parse(*args, **kw):
        # Parseia os parâmetros de busca para localizar elementos.
        item = ''
        timeout = 15

        if len(args) == 1:
            item = args[0]
        elif len(args) == 2:
            item, timeout = args[0], args[1]
        
        timeout = kw.get('timeout', timeout)

        if item:
            if '/' in item:
                by = By.XPATH
            else:
                by = By.CSS_SELECTOR
        else:
            if 'xpath' in kw:
                by, item = By.XPATH, kw['xpath']
            elif 'css' in kw:
                by, item = By.CSS_SELECTOR, kw['css']
            elif 'css_selector' in kw:
                by, item = By.CSS_SELECTOR, kw['css_selector']
            elif 'id' in kw:
                by, item = By.ID, kw['id']
            elif 'link_text' in kw:
                by, item = By.LINK_TEXT, kw['link_text']
            elif 'class_name' in kw:
                by, item = By.CLASS_NAME, kw['class_name']
            elif 'name' in kw:
                by, item = By.NAME, kw['name']
            elif 'tag_name' in kw:
                by, item = By.TAG_NAME, kw['tag_name']
        
        locator = (by, item)
        return (locator, timeout)

def converter_pra_funcao_de_driver(fcn):
    # Converte uma função para uma função que recebe o driver como parâmetro.
    arg_info = inspect.getfullargspec(fcn) # Pega informações sobre os argumentos da função.
    
    if len(arg_info.args) == 0: # É uma função sem parâmetros
        ret = lambda driver: fcn()
    elif len(arg_info.args) == 1 and arg_info.args[0] == 'self': # É um bound method sem parâmetros
        ret = lambda driver: fcn()
    elif len(arg_info.args) == 1 and arg_info.args[0] == 'driver': # É uma função que recebe o driver como parâmetro
        ret = fcn
    else:
        raise Exception('A função deve ser sem argumentos ou com apenas "driver" como argumento.')
    
    return ret # Retorna a função convertida.

def mapear_elemento(self, *args, **kw):
    # Mapear um único elemento.
    locator, timeout = LocatorParser.parse(*args, **kw) # Parseia os parâmetros de busca.
    
    e = WebDriverWait(self, timeout).until(EC.presence_of_element_located(locator)) # Espera até o elemento estar presente.
    
    # Armazena informações para recarregar o elemento posteriormente.
    e.reload_self = self
    e.reload_args = args
    e.reload_kw = kw
    e.reload_index = None

    return e # Retorna o elemento encontrado.

def mapear_elementos(self, *args, **kw):
    # Mapear múltiplos elementos.
    locator, timeout = LocatorParser.parse(*args, **kw) # Parseia os parâmetros de busca.

    l = WebDriverWait(self, timeout).until(EC.presence_of_all_elements_located(locator)) # Espera até todos os elementos estarem presentes.

    # Armazena informações para recarregar os elementos posteriormente.
    for index, e in enumerate(l):
        e.reload_self = self
        e.reload_args = args
        e.reload_kw = kw
        e.reload_index = index

    return l # Retorna a lista de elementos encontrados.

def apertar_teclas(self, other):
    self.send_keys(other)
    return self

def esperar(self, fcn, timeout=60):
    # Espera por "timeout" segundos até que a condição definida por "fcn" seja verdadeira.
    condicao = converter_pra_funcao_de_driver(fcn)
    return WebDriverWait(self, timeout).until( condicao )

def reload(self):
    # Recarrega o elemento atual.
    if isinstance(self, BrowserSimples):
        return self
    
    try:
        self.reload_self
    except:
        return self

    if self.reload_index == None:
        return self.reload_self.reload().mapear_elemento(*self.reload_args, **self.reload_kw)
    else:
        return self.reload_self.reload().mapear_elementos(*self.reload_args, **self.reload_kw)[self.reload_index]

def limpar(self):
    # Limpa o conteúdo do elemento (útil para campos de texto).
    self.clear()
    return self

def highlight(self, style='background: yellow; border: 2px solid red;', t=0.3):
    # Destaca o elemento visualmente com a cor especificada por "style" por "t" segundos.
    driver = self.parent

    def apply_style(s):
        driver.execute_script("arguments[0].setAttribute('style', arguments[1]);", self, s) # Aplica o estilo ao elemento.

    original_style = self.get_attribute('style') # Pega o estilo original do elemento.
    apply_style(style) # Aplica o novo estilo.
    time.sleep(t) # Espera o tempo especificado.
    apply_style(original_style) # Restaura o estilo original.
    return self # Retorna o próprio elemento.

def focar(self):
    # Move o foco para o elemento e o destaca visualmente.
    driver = self.parent
    ActionChains(driver).move_to_element(self).perform()
    driver.execute_script("arguments[0].scrollIntoView()", self)
    self.highlight()
    return self

def clicar(self, focar=True, tipo='normal', timeout: int=10, ctrl=False, shift=False, alt=False):
    # Clica no elemento, com opções para foco, tipo de clique e teclas modificadoras.
    driver = self.parent
    if focar:
        self.focar() # Foca no elemento antes de clicar.

    if any([ctrl, shift, alt]): # Pressiona as teclas modificadoras antes do clique.
        ac_teclas = ActionChains(driver).move_to_element(self)
        if ctrl: # Se ctrl for True, pressiona a tecla CTRL.
            ac_teclas = ac_teclas.key_down(Keys.CONTROL)
        if shift: # Se shift for True, pressiona a tecla SHIFT.
            ac_teclas = ac_teclas.key_down(Keys.SHIFT)    
        if alt: # Se alt for True, pressiona a tecla ALT.
            ac_teclas = ac_teclas.key_down(Keys.ALT)
        ac_teclas.perform()
        
    if tipo == 'js': # Clique via JavaScript
        driver.execute_script("arguments[0].click();", self)
    elif tipo == 'ac': # Clique via ActionChains
        ActionChains(driver).move_to_element(self).click(self).perform()
    else: # Clique normal
        WebDriverWait(driver, timeout).until(ElementToBeClickable(self)) # Espera o elemento estar clicável
        self.click()

    if any([ctrl, shift, alt]): # Libera as teclas modificadoras após o clique.
        ac_teclas = ActionChains(driver).move_to_element(self)
        if ctrl: # Se ctrl for True, libera a tecla CTRL.
            ac_teclas = ac_teclas.key_up(Keys.CONTROL)
        if shift: # Se shift for True, libera a tecla SHIFT.
            ac_teclas = ac_teclas.key_up(Keys.SHIFT)    
        if alt: # Se alt for True, libera a tecla ALT.
            ac_teclas = ac_teclas.key_up(Keys.ALT)
        ac_teclas.perform()

    return self # Retorna o próprio elemento.

@property
def texto(self):
    # Retorna o texto do elemento, removendo espaços em branco antes e depois do texto.s
    return str(self.text).strip()

# Adiciona os métodos à classe BrowserSimples e WebElement ( Técnica Monkey Patching )
BrowserSimples.mapear_elemento = mapear_elemento
BrowserSimples.mapear_elementos = mapear_elementos
BrowserSimples.reload = reload
BrowserSimples.esperar = esperar

WebElement.mapear_elemento = mapear_elemento
WebElement.mapear_elementos = mapear_elementos
WebElement.reload = reload
WebElement.highlight = highlight
WebElement.limpar = limpar
WebElement.__lshift__ = apertar_teclas
WebElement.digitar = apertar_teclas
WebElement.clicar = clicar
WebElement.focar = focar
WebElement.texto = texto