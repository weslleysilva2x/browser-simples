#!python3
# coding: utf-8

from browser_simples import BrowserSimples

def logar_no_portal(usuario, senha):
    with BrowserSimples.abrir_navegador() as driver:
        driver.ir_para('https://the-internet.herokuapp.com/login') # Navega para a página de login
        
        driver.mapear_elemento('#username').digitar(usuario) # Preenche o campo de usuário
        driver.mapear_elemento('#password').digitar(senha) # Preenche o campo de senha
        driver.mapear_elemento('button[type="submit"]').clicar() # Clica no botão de login
        
        mensagem = driver.mapear_elemento('#flash').texto # Retorna o texto da mensagem de feedback ao tentar logar
        return mensagem

if __name__ == "__main__":
    usuario_teste = "tomsmith"
    senha_teste = "SuperSecretPassword!"
    
    resultado = logar_no_portal(usuario_teste, senha_teste)
    print("Resultado do login:", resultado)
