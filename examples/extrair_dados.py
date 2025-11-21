#!python3
# coding: utf-8

import time # Biblioteca para manipulação de tempo e pausas

import openpyxl # Biblioteca para manipulação de arquivos Excel

from browser_simples import BrowserSimples # Importa a classe BrowserSimples para automação do navegador

def exportar_dados_para_excel(dados, path_saida):
    # Cria uma planilha Excel para armazenar os dados extraídos
    wb = openpyxl.Workbook() #
    ws = wb.active
    ws.title = "Cursos UVA"
    ws.append(['Modalidade', 'Curso', 'Duração', 'Próxima Turma', 'Link'])
    
    for dado in dados:
        ws.append([dado['modalidade'], dado['curso'], dado['duracao'], dado['proxima_turma'], dado['link']])
    wb.save(f'{path_saida}.xlsx')

    print(f'Planilha salva em "{path_saida}.xlsx"')
    
def extrair_dados():
    dados = []
    with BrowserSimples.abrir_navegador() as driver:
        # Navega até a página de graduação da UVA
        driver.ir_para('https://www.uva.br/graduacao/')
        
        # Tenta clicar no botão de aceitar cookies, se aparecer
        try:
            driver.mapear_elemento('//button[@id="adopt-accept-all-button"]', timeout=1).clicar()
        except:
            pass
    
        # Mapeia as modalidades disponíveis
        modalidades = driver.mapear_elementos('//div[@class="graduation__tabs"]/label', timeout=1)
        for e_modalidade in modalidades: # Itera sobre cada modalidade
            modalidade = e_modalidade.texto # Obtém o texto da modalidade
            e_modalidade.clicar(tipo='js') # Clica na aba da modalidade atual usando JavaScript

            def fcn_abrir():
                driver.abrir_link_em_nova_aba(
                    driver.mapear_elemento(
                        '//div[@class="graduation__body"]//div[@class="graduation__allcourses"]/a'
                    , timeout=1).get_attribute('href')
                )

            # Abre a página de cursos da modalidade em nova aba usando a função definida
            with driver.abrir_e_ir_pra_nova_aba(fcn_abrir): 
                time.sleep(5)  # Espera a página carregar completamente

                # Carrega todos os cursos clicando no botão "Ver Mais" até que ele desapareça
                while True:
                    try:
                        btn_ver_mais = driver.mapear_elemento('//button[@data-load-more]', timeout=3)
                    except:
                        break
                    else:
                        btn_ver_mais.clicar(tipo='js')
                        time.sleep(5)  # Espera os novos cursos carregarem

                # Itera sobre cada curso listado
                for e_curso in driver.mapear_elementos('//div[@class="list__course"]', timeout=1): 
                    # Obtém o link do curso
                    link_do_curso = e_curso.mapear_elemento('./a', timeout=1).get_attribute('href')
                    # Obtém o nome do curso
                    curso = e_curso.mapear_elemento('.//p[@class="course__title"]', timeout=1).texto
                    try:
                        # Obtém a duração do curso ( Nem todos os cursos possuem essa informação )
                        duracao = e_curso.mapear_elemento(
                            './/div[@class="course__info course__info--duration"]/p[@class="info__text"]',
                        timeout=1).texto 
                    except:
                        duracao = 'N/A'
                    
                    try:
                        # Obtém a próxima turma do curso ( Nem todos os cursos possuem essa informação )
                        proxima_turma = e_curso.mapear_elemento(
                            './/div[@class="course__info"]/p[@class="info__text"]',
                        timeout=1).texto 
                    except:
                        proxima_turma = 'N/A'

                    # Armazena os dados extraídos
                    dados.append({
                        'modalidade': modalidade,
                        'curso': curso,
                        'duracao': duracao,
                        'proxima_turma': proxima_turma,
                        'link': link_do_curso
                    })
    return dados # Retorna a lista de dados extraídos

if __name__ == "__main__":
    dados_extraidos = extrair_dados() # Extrai os dados dos cursos
    exportar_dados_para_excel(dados_extraidos, 'cursos_uva') # Exporta os dados para uma planilha Excel