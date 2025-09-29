import pandas as pd
import tabula
import pdfplumber
import camelot
from pdf2image import convert_from_path
import pytesseract
import re
import os
from datetime import datetime

def extrair_tabelas_tabula(pdf_path):
    """Extrai tabelas usando tabula-py"""
    try:
        dfs = tabula.read_pdf(
            pdf_path,
            pages='all',
            multiple_tables=True,
            lattice=False,
            stream=True,
            guess=False,
            encoding='utf-8',
            pandas_options={'header': None}
        )
        return dfs
    except Exception as e:
        print(f"Erro ao extrair com tabula: {e}")
        return []

def extrair_tabelas_camelot(pdf_path):
    """Extrai tabelas usando camelot"""
    try:
        tables = camelot.read_pdf(
            pdf_path,
            flavor='stream',
            pages='all',
            strip_text='\n',
            suppress_stdout=True
        )
        return [table.df for table in tables]
    except Exception as e:
        print(f"Erro ao extrair com camelot: {e}")
        return []

def extrair_texto_pdfplumber(pdf_path):
    """Extrai texto usando pdfplumber"""
    try:
        all_text = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    all_text.append(text)
        return "\n".join(all_text)
    except Exception as e:
        print(f"Erro ao extrair com pdfplumber: {e}")
        return ""

def extrair_com_ocr(pdf_path):
    """Extrai texto de PDFs baseados em imagem usando OCR"""
    try:
        images = convert_from_path(pdf_path)
        text = "\n".join([pytesseract.image_to_string(image) for image in images])
        return text
    except Exception as e:
        print(f"Erro ao extrair com OCR: {e}")
        return ""

def processar_extrato(pdf_path):
    """Processa o extrato bancário e retorna um DataFrame organizado"""
    print(f"\nProcessando arquivo: {pdf_path}")
    
    # Tentativa 1: Extração direta de tabelas com tabula
    print("Tentando extrair com tabula-py...")
    dfs_tabula = extrair_tabelas_tabula(pdf_path)
    if dfs_tabula and len(dfs_tabula[0]) > 3:
        df = pd.concat(dfs_tabula, ignore_index=True)
        print("Dados extraídos com tabula-py")
        return limpar_dados(df)
    
    # Tentativa 2: Extração com camelot
    print("Tentando extrair com camelot...")
    dfs_camelot = extrair_tabelas_camelot(pdf_path)
    if dfs_camelot and len(dfs_camelot[0]) > 3:
        df = pd.concat(dfs_camelot, ignore_index=True)
        print("Dados extraídos com camelot")
        return limpar_dados(df)
    
    # Tentativa 3: Extração de texto com pdfplumber
    print("Tentando extrair com pdfplumber...")
    texto = extrair_texto_pdfplumber(pdf_path)
    if texto:
        print("Dados extraídos com pdfplumber")
        return processar_texto(texto)
    
    # Tentativa 4: OCR para PDFs de imagem
    print("Tentando extrair com OCR...")
    texto_ocr = extrair_com_ocr(pdf_path)
    if texto_ocr:
        print("Dados extraídos com OCR")
        return processar_texto(texto_ocr)
    
    print("Não foi possível extrair dados do PDF")
    return pd.DataFrame()

def limpar_dados(df):
    """Limpa e organiza o DataFrame"""
    # Remover linhas completamente vazias
    df = df.dropna(how='all')
    
    # Remover colunas completamente vazias
    df = df.dropna(axis=1, how='all')
    
    # Resetar índice
    df = df.reset_index(drop=True)
    
    # Tentar identificar cabeçalho
    counts = df.apply(lambda x: x.astype(str).str.contains(r'[a-zA-Z]').sum(), axis=0)
    header_row = counts.idxmax() if counts.max() > 0 else None
    
    if header_row is not None:
        new_header = df.iloc[header_row]
        df = df.drop(header_row)
        df.columns = new_header
        df = df.reset_index(drop=True)
    
    # Remover linhas inválidas
    df = df[df.apply(lambda x: x.astype(str).str.strip().ne('').sum(), axis=1) >= 2]
    
    return df

def processar_texto(texto):
    """Processa texto bruto para extrair transações bancárias"""
    linhas = texto.split('\n')
    dados = []
    
    # Padrões para Banco do Brasil
    padrao_data = re.compile(r'\d{2}/\d{2}/\d{4}|\d{2}/\d{2}')
    padrao_valor = re.compile(r'[\d\.]+,\d{2}')
    
    for linha in linhas:
        linha = linha.strip()
        if not linha or len(linha) < 10:
            continue
        
        # Encontrar data e valor
        datas = padrao_data.findall(linha)
        valores = padrao_valor.findall(linha)
        
        if datas and valores:
            data = datas[0]
            valor = valores[-1]
            
            # Descrição é o texto entre data e valor
            desc_start = linha.find(data) + len(data)
            desc_end = linha.rfind(valor)
            descricao = linha[desc_start:desc_end].strip()
            
            dados.append([data, descricao, valor])
    
    if dados:
        df = pd.DataFrame(dados, columns=['Data', 'Descrição', 'Valor'])
        
        # Converter tipos de dados
        try:
            # Adiciona o ano se não estiver completo (para datas como DD/MM)
            df['Data'] = df['Data'].apply(lambda x: f"{x}/2024" if len(x.split('/')) == 2 else x)
            df['Data'] = pd.to_datetime(df['Data'], dayfirst=True, errors='coerce')
            df['Valor'] = df['Valor'].str.replace('.', '').str.replace(',', '.').astype(float)
        except Exception as e:
            print(f"Erro na conversão de dados: {e}")
        
        return df
    else:
        return pd.DataFrame()

def exportar_resultado(df, pdf_path):
    """Exporta o resultado para Excel e CSV"""
    if df.empty:
        print("Nenhum dado para exportar")
        return
    
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Criar pasta 'resultados' se não existir
    output_dir = os.path.join(os.path.dirname(pdf_path), "resultados")
    os.makedirs(output_dir, exist_ok=True)
    
    # Exportar para Excel
    excel_file = os.path.join(output_dir, f"{base_name}_extrato_{timestamp}.xlsx")
    df.to_excel(excel_file, index=False)
    print(f"\nDados exportados para: {excel_file}")
    
    # Exportar para CSV
    csv_file = os.path.join(output_dir, f"{base_name}_extrato_{timestamp}.csv")
    df.to_csv(csv_file, index=False, sep=';', decimal=',', encoding='utf-8-sig')
    print(f"Dados exportados para: {csv_file}")

def main():
    # Nome do arquivo PDF
    pdf_file = "banco do brasil-abril-25.pdf"
    
    # Caminho completo do arquivo
    script_dir = os.path.dirname(os.path.abspath(__file__))
    pdf_path = os.path.join(script_dir, pdf_file)
    
    # Verifica se o arquivo existe
    if not os.path.isfile(pdf_path):
        print(f"\nArquivo não encontrado: {pdf_path}")
        print("Por favor, verifique se:")
        print(f"1. O arquivo '{pdf_file}' está na mesma pasta do script")
        print("2. O nome do arquivo está exatamente como acima (incluindo maiúsculas e espaços)")
        return
    
    # Processa o extrato
    print("\nIniciando processamento do extrato bancário...")
    df = processar_extrato(pdf_path)
    
    if not df.empty:
        print("\nResumo dos dados extraídos:")
        print(df.head())
        exportar_resultado(df, pdf_path)
    else:
        print("\nNão foi possível extrair dados do extrato.")
        print("Sugestões:")
        print("1. Verifique se o PDF não está protegido por senha")
        print("2. O formato pode ser muito complexo - entre em contato para ajustes específicos")

if __name__ == "__main__":
    main()