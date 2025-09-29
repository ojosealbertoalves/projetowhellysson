import pandas as pd
from datetime import datetime

# Carregar o arquivo Excel
file_path = 'MLS-06-12.xlsx'
df = pd.read_excel(file_path)

# Função para converter o formato da data
def convert_date_format(date_str):
    if pd.isna(date_str):  # Verifica se é valor nulo
        return date_str
    try:
        # Converte de string para objeto datetime
        date_obj = datetime.strptime(str(date_str), '%m/%d/%Y')
        # Formata para o novo padrão
        return date_obj.strftime('%d/%m/%Y')
    except:
        return date_str  # Retorna original se não conseguir converter

# Aplicar a conversão nas colunas de data
df['Lst Date'] = df['Lst Date'].apply(convert_date_format)
df['Close Date'] = df['Close Date'].apply(convert_date_format)

# Salvar o arquivo com as alterações
output_file = 'MLS-06-12_updated.xlsx'
df.to_excel(output_file, index=False)

print(f'Arquivo atualizado salvo como: {output_file}')