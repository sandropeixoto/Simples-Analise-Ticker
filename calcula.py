import yfinance as yf
import pandas as pd

def calcular_fundamentos_historicos(ticker, ano):
    # Ajuste para tickers brasileiros
    simbolo = f"{ticker}.SA" if not ticker.endswith(".SA") else ticker
    acao = yf.Ticker(simbolo)
    
    print(f"Buscando dados contábeis de {simbolo} para o ano {ano}...")

    # 1. Obtendo as tabelas financeiras (Anuais)
    # O yfinance geralmente traz os últimos 4 ou 5 anos de balanços
    balanco = acao.balance_sheet
    dre = acao.financials
    
    # 2. Convertendo as colunas (datas) para apenas o ANO para facilitar a busca
    # As colunas vêm como '2023-12-31', vamos extrair apenas o ano
    anos_disponiveis_balanco = balanco.columns.year
    anos_disponiveis_dre = dre.columns.year
    
    if int(ano) not in anos_disponiveis_balanco or int(ano) not in anos_disponiveis_dre:
        print(f"ERRO: Dados contábeis de {ano} não disponíveis no Yahoo Finance.")
        print(f"Anos encontrados: {list(anos_disponiveis_balanco)}")
        return

    # Seleciona a coluna da data correspondente ao ano solicitado
    # (Geralmente é o fechamento do ano, ex: 2022-12-31)
    coluna_data = [col for col in balanco.columns if col.year == int(ano)][0]
    
    try:
        # --- CÁLCULO DO VPA (Valor Patrimonial por Ação) ---
        # VPA = Patrimônio Líquido / Número de Ações
        
        # Tenta pegar o Patrimônio Líquido (varias chaves possíveis dependendo da empresa)
        patrimonio_liquido = None
        chaves_pl = ['Stockholders Equity', 'Total Stockholder Equity', 'Total Equity Gross Minority Interest']
        
        for chave in chaves_pl:
            if chave in balanco.index:
                patrimonio_liquido = balanco.loc[chave, coluna_data]
                break
        
        if patrimonio_liquido is None:
            raise ValueError("Não foi possível encontrar a linha de Patrimônio Líquido.")

        # --- CÁLCULO DO LPA (Lucro por Ação) ---
        # LPA = Lucro Líquido / Número de Ações
        
        lucro_liquido = None
        chaves_lucro = ['Net Income', 'Net Income Common Stockholders']
        
        for chave in chaves_lucro:
            if chave in dre.index:
                lucro_liquido = dre.loc[chave, coluna_data]
                break
                
        if lucro_liquido is None:
            raise ValueError("Não foi possível encontrar a linha de Lucro Líquido.")

        # --- NÚMERO DE AÇÕES NA ÉPOCA ---
        # O yfinance tem uma função difícil de usar para histórico exato de ações.
        # Vamos usar o 'Basic Average Shares' da DRE que é o usado para o LPA oficial.
        acoes_circulacao = None
        if 'Basic Average Shares' in dre.index:
             acoes_circulacao = dre.loc['Basic Average Shares', coluna_data]
        elif 'Basic EPS' in dre.index and lucro_liquido:
            # Engenharia reversa se não tiver o número de ações explícito
            # Ações = Lucro / LPA (Basic EPS)
            lpa_relatado = dre.loc['Basic EPS', coluna_data]
            acoes_circulacao = lucro_liquido / lpa_relatado
        
        if not acoes_circulacao:
            # Fallback: Tenta pegar o número de ações atual (menos preciso para passado distante)
            acoes_circulacao = acao.info.get('sharesOutstanding')
            print("AVISO: Usando número de ações atual (pode haver distorção no histórico).")

        # --- RESULTADOS FINAIS ---
        vpa_historico = patrimonio_liquido / acoes_circulacao
        lpa_historico = lucro_liquido / acoes_circulacao

        print("-" * 40)
        print(f"RESULTADOS PARA {ticker.upper()} EM {ano}:")
        print(f"Patrimônio Líquido: R$ {patrimonio_liquido:,.2f}")
        print(f"Lucro Líquido:      R$ {lucro_liquido:,.2f}")
        print(f"Ações Consideradas: {acoes_circulacao:,.0f}")
        print("-" * 40)
        print(f"VPA ({ano}): R$ {vpa_historico:.2f}")
        print(f"LPA ({ano}): R$ {lpa_historico:.2f}")
        print("-" * 40)

    except Exception as e:
        print(f"Erro ao calcular: {e}")

# --- Teste ---
t = input("Ticker: ")
a = input("Ano: ")
calcular_fundamentos_historicos(t, a)