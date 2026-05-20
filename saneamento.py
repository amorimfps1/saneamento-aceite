#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import os
import glob
import re
from pathlib import Path
from collections import defaultdict

# Configurações
BASE_DIR = Path(__file__).parent
PLANILHA_SANEADA = BASE_DIR / "planilha_saneada.csv"
PLANILHAS_ANTIGAS_DIR = BASE_DIR / "PLANILHAS ANTIGAS"
OUTPUT_DIR = BASE_DIR / "saida"

# Criar pasta de saída
OUTPUT_DIR.mkdir(exist_ok=True)


def detect_encoding(file_path):
    """Detecta encoding do arquivo (UTF-8 ou Latin1)."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            f.read()
        return 'utf-8'
    except:
        return 'latin1'


def detect_delimiter(file_path, encoding):
    """Detecta delimitador do CSV (vírgula, ponto-e-vírgula ou tabulação)."""
    with open(file_path, 'r', encoding=encoding) as f:
        first_line = f.readline()
    
    # Contar ocorrências de cada delimitador
    commas = first_line.count(',')
    semicolons = first_line.count(';')
    tabs = first_line.count('\t')
    
    if semicolons > commas and semicolons > tabs:
        return ';'
    elif tabs > commas:
        return '\t'
    else:
        return ','


def read_csv_flexible(file_path):
    """Lê CSV detectando automaticamente encoding e delimitador."""
    encoding = detect_encoding(file_path)
    delimiter = detect_delimiter(file_path, encoding)
    
    try:
        df = pd.read_csv(file_path, encoding=encoding, delimiter=delimiter)
        return df, encoding, delimiter
    except Exception as e:
        print(f"Erro ao ler {file_path}: {e}")
        return None, encoding, delimiter


def normalize_email(email):
    """Normaliza email: remove espaços e converte para minúsculas."""
    if pd.isna(email) or email == '':
        return ''
    return str(email).strip().lower()


def detect_email_column(df):
    """Detecta coluna de email automaticamente."""
    email_patterns = ['email', 'e-mail', 'e mail', 'email principal', 'correio', 'msg']
    
    for col in df.columns:
        col_lower = col.lower()
        for pattern in email_patterns:
            if pattern in col_lower:
                return col
    
    return None


def detect_acceptance_column(df):
    """Detecta coluna de aceite/notícias automaticamente."""
    acceptance_patterns = [
        'aceita receber', 'aceito receber', 'autorizo receber',
        'receber notícias', 'receber informações',
        'newsletter', 'comunicação', 'newsletter',
        'news', 'correspondence', 'autorização'
    ]
    
    for col in df.columns:
        col_lower = col.lower()
        for pattern in acceptance_patterns:
            if pattern in col_lower:
                return col
    
    return None


def normalize_response(response):
    """Normaliza resposta para SIM, NAO ou vazio."""
    if pd.isna(response) or response == '':
        return ''
    
    resp = str(response).strip().upper()
    
    # Remover acentos comuns para normalização
    resp = resp.replace('Á', 'A').replace('À', 'A').replace('Ã', 'A')
    resp = resp.replace('É', 'E').replace('Ê', 'E')
    resp = resp.replace('Í', 'I')
    resp = resp.replace('Ó', 'O').replace('Õ', 'O')
    resp = resp.replace('Ú', 'U')
    resp = resp.replace('Ç', 'C')
    
    sim_values = ['SIM', 'S', 'YES', 'TRUE', 'VERDADEIRO', '1', 'ACEITO', 'ACEITA', 'AUTORIZO', 'OK']
    nao_values = ['NAO', 'NÃO', 'N', 'NO', 'FALSE', 'FALSO', '0', 
                  'NAO ACEITO', 'NÃO ACEITO', 'NAO AUTORIZO', 'NÃO AUTORIZO']
    
    # Verificar SIM
    for val in sim_values:
        if val in resp or resp in val:
            return 'SIM'
    
    # Verificar NAO
    for val in nao_values:
        if val in resp or resp in val:
            return 'NAO'
    
    return ''


def validate_planilha_saneada(df):
    """Valida planilha_saneada.csv e detecta duplicatas."""
    errors = []
    
    # Renomear coluna de email se necessário
    email_col = None
    if 'EMAIL' in df.columns:
        email_col = 'EMAIL'
    elif 'email' in df.columns:
        email_col = 'email'
    elif 'e-mail' in df.columns:
        email_col = 'e-mail'
    else:
        email_col = detect_email_column(df)
    
    if not email_col:
        errors.append("Coluna de email não encontrada")
    else:
        df.rename(columns={email_col: 'email'}, inplace=True)
    
    if 'IDMCJB' not in df.columns:
        errors.append("Coluna 'IDMCJB' não encontrada")
    
    if errors:
        for error in errors:
            print(f"ERRO: {error}")
        return None
    
    # Verificar duplicatas de IDMCJB
    dup_idmcjb = df[df.duplicated(subset=['IDMCJB'], keep=False)]
    if not dup_idmcjb.empty:
        print(f"\n⚠ AVISO: Encontrados {len(dup_idmcjb)} registros com IDMCJB duplicados")
        print("  Exemplo de IDs duplicados:")
        dup_ids = dup_idmcjb['IDMCJB'].unique()[:5]
        for did in dup_ids:
            count = len(dup_idmcjb[dup_idmcjb['IDMCJB'] == did])
            print(f"    - {did}: {count} vezes")
        print("  Mantendo o primeiro registro de cada IDMCJB duplicado...\n")
        df = df.drop_duplicates(subset=['IDMCJB'], keep='first').reset_index(drop=True)
    
    # Verificar duplicatas de email (ignorando vazios)
    df_with_email = df[df['email'].notna() & (df['email'] != '')]
    dup_emails = df_with_email[df_with_email.duplicated(subset=['email'], keep=False)]
    if not dup_emails.empty:
        num_dup = len(dup_emails[dup_emails.duplicated(subset=['email'], keep=False)])
        print(f"\n⚠ AVISO: Encontrados {num_dup} registros com e-mails duplicados")
        print("  Exemplo de e-mails duplicados:")
        dup_email_list = dup_emails['email'].unique()[:5]
        for demail in dup_email_list:
            count = len(df_with_email[df_with_email['email'] == demail])
            print(f"    - {demail}: {count} vezes")
        print("  Mantendo o primeiro registro de cada e-mail duplicado...\n")
        df = df.drop_duplicates(subset=['email'], keep='first').reset_index(drop=True)
    
    return df


def process_old_spreadsheets():
    """Processa todas as planilhas antigas."""
    email_responses = defaultdict(list)  # email -> [(resposta, arquivo)]
    
    if not PLANILHAS_ANTIGAS_DIR.exists():
        print(f"Aviso: Pasta {PLANILHAS_ANTIGAS_DIR} não encontrada")
        return email_responses
    
    csv_files = glob.glob(str(PLANILHAS_ANTIGAS_DIR / "*.csv"))
    
    print(f"\nProcessando {len(csv_files)} arquivos antigos...")
    
    for file_path in csv_files:
        df, encoding, delimiter = read_csv_flexible(file_path)
        
        if df is None:
            print(f"  ⚠ Erro ao ler: {Path(file_path).name}")
            continue
        
        # Detectar colunas
        email_col = detect_email_column(df)
        acceptance_col = detect_acceptance_column(df)
        
        if not email_col:
            print(f"  ⚠ Coluna de email não encontrada em: {Path(file_path).name}")
            continue
        
        if not acceptance_col:
            print(f"  ⚠ Coluna de aceite não encontrada em: {Path(file_path).name}")
            continue
        
        # Processar cada linha
        for idx, row in df.iterrows():
            email = normalize_email(row[email_col])
            response = normalize_response(row[acceptance_col])
            
            if email and response:
                file_name = Path(file_path).name
                email_responses[email].append({
                    'resposta': response,
                    'arquivo': file_name
                })
        
        print(f"  ✓ {Path(file_path).name}")
    
    return email_responses


def consolidate_responses(email_responses):
    """Consolida respostas por email, detectando conflitos."""
    consolidated = {}
    ambiguous = {}
    
    for email, responses in email_responses.items():
        respostas_set = set([r['resposta'] for r in responses])
        
        if len(respostas_set) == 1:
            # Todos com a mesma resposta
            resposta = list(respostas_set)[0]
            consolidated[email] = {
                'resposta': resposta,
                'status': 'CONSOLIDADO',
                'qtd': len(responses),
                'arquivos': list(set([r['arquivo'] for r in responses])),
                'detalhes': responses
            }
        elif len(respostas_set) > 1:
            # Respostas conflitantes
            ambiguous[email] = {
                'respostas': respostas_set,
                'status': 'RESPOSTA AMBIGUA - REVISAR',
                'qtd': len(responses),
                'arquivos': list(set([r['arquivo'] for r in responses])),
                'detalhes': responses
            }
        else:
            # Respostas vazias
            consolidated[email] = {
                'resposta': '',
                'status': 'SEM_RESPOSTA',
                'qtd': len(responses),
                'arquivos': list(set([r['arquivo'] for r in responses])),
                'detalhes': responses
            }
    
    return consolidated, ambiguous


def merge_with_planilha_saneada(df_saneada, consolidated, ambiguous, email_responses):
    """Mescla resultado com planilha_saneada."""
    df_result = df_saneada.copy()
    
    df_result['aceita_receber_noticias'] = ''
    df_result['status_aceite'] = ''
    df_result['qtd_ocorrencias'] = 0
    df_result['arquivos_origem'] = ''
    df_result['detalhe_origem'] = ''
    
    for idx, row in df_result.iterrows():
        email = normalize_email(row['email'])
        
        if not email or email == '':
            df_result.at[idx, 'status_aceite'] = 'EMAIL VAZIO NA PLANILHA SANEADA'
            continue
        
        if email in consolidated:
            cons = consolidated[email]
            df_result.at[idx, 'aceita_receber_noticias'] = cons['resposta']
            df_result.at[idx, 'status_aceite'] = cons['status']
            df_result.at[idx, 'qtd_ocorrencias'] = cons['qtd']
            df_result.at[idx, 'arquivos_origem'] = ' | '.join(cons['arquivos'])
            
            # Detalhe de origem
            detalhe = []
            for det in cons['detalhes']:
                detalhe.append(f"{det['arquivo']}: {det['resposta']}")
            df_result.at[idx, 'detalhe_origem'] = ' | '.join(detalhe)
        
        elif email in ambiguous:
            amb = ambiguous[email]
            df_result.at[idx, 'aceita_receber_noticias'] = ''
            df_result.at[idx, 'status_aceite'] = amb['status']
            df_result.at[idx, 'qtd_ocorrencias'] = amb['qtd']
            df_result.at[idx, 'arquivos_origem'] = ' | '.join(amb['arquivos'])
            
            # Detalhe de origem
            detalhe = []
            for det in amb['detalhes']:
                detalhe.append(f"{det['arquivo']}: {det['resposta']}")
            df_result.at[idx, 'detalhe_origem'] = ' | '.join(detalhe)
        
        else:
            df_result.at[idx, 'status_aceite'] = 'SEM RESPOSTA ENCONTRADA'
    
    return df_result


def generate_output_files(df_result, df_saneada, consolidated, ambiguous):
    """Gera todos os arquivos de saída."""
    
    # 1. planilha_saneada_com_aceite_por_idmcjb.csv
    output_file1 = OUTPUT_DIR / "planilha_saneada_com_aceite_por_idmcjb.csv"
    df_result.to_csv(output_file1, index=False, encoding='utf-8-sig')
    print(f"\n✓ {output_file1.name}")
    
    # 2. idmcjb_aceite_resumo.csv
    df_resumo = df_result[['IDMCJB', 'email', 'aceita_receber_noticias', 'status_aceite']].copy()
    output_file2 = OUTPUT_DIR / "idmcjb_aceite_resumo.csv"
    df_resumo.to_csv(output_file2, index=False, encoding='utf-8-sig')
    print(f"✓ {output_file2.name}")
    
    # 3. respostas_ambiguas_para_revisar.csv
    ambiguous_data = []
    for email, amb in ambiguous.items():
        idmcjb = None
        for idx, row in df_saneada.iterrows():
            if normalize_email(row['email']) == email:
                idmcjb = row['IDMCJB']
                break
        
        ambiguous_data.append({
            'IDMCJB': idmcjb,
            'email': email,
            'respostas_conflitantes': ' | '.join(amb['respostas']),
            'qtd_ocorrencias': amb['qtd'],
            'arquivos_origem': ' | '.join(amb['arquivos']),
            'detalhe_origem': ' | '.join([f"{d['arquivo']}: {d['resposta']}" for d in amb['detalhes']])
        })
    
    if ambiguous_data:
        df_ambiguous = pd.DataFrame(ambiguous_data)
        output_file3 = OUTPUT_DIR / "respostas_ambiguas_para_revisar.csv"
        df_ambiguous.to_csv(output_file3, index=False, encoding='utf-8-sig')
        print(f"✓ {output_file3.name}")
    else:
        print(f"ℹ respostas_ambiguas_para_revisar.csv (vazio - nenhuma resposta ambígua)")
    
    # 4. idmcjb_sem_resposta_encontrada.csv
    df_sem_resposta = df_result[df_result['status_aceite'] == 'SEM RESPOSTA ENCONTRADA']
    if not df_sem_resposta.empty:
        df_sem_resposta = df_sem_resposta[['IDMCJB', 'email', 'status_aceite']].copy()
        output_file4 = OUTPUT_DIR / "idmcjb_sem_resposta_encontrada.csv"
        df_sem_resposta.to_csv(output_file4, index=False, encoding='utf-8-sig')
        print(f"✓ {output_file4.name}")
    else:
        print(f"ℹ idmcjb_sem_resposta_encontrada.csv (vazio - todas as respostas encontradas)")
    
    # 5. todas_respostas_encontradas_por_email.csv
    todas_respostas = []
    for email, cons in consolidated.items():
        todas_respostas.append({
            'email': email,
            'aceita_receber_noticias': cons['resposta'],
            'status': cons['status'],
            'qtd_ocorrencias': cons['qtd'],
            'arquivos_origem': ' | '.join(cons['arquivos']),
            'detalhe_origem': ' | '.join([f"{d['arquivo']}: {d['resposta']}" for d in cons['detalhes']])
        })
    
    if todas_respostas:
        df_todas = pd.DataFrame(todas_respostas)
        output_file5 = OUTPUT_DIR / "todas_respostas_encontradas_por_email.csv"
        df_todas.to_csv(output_file5, index=False, encoding='utf-8-sig')
        print(f"✓ {output_file5.name}")
    else:
        print(f"ℹ todas_respostas_encontradas_por_email.csv (vazio)")


def print_summary(df_saneada, df_result, consolidated, ambiguous):
    """Imprime resumo da execução."""
    total_pessoas = len(df_saneada)
    total_respostas_encontradas = len(consolidated) + len(ambiguous)
    total_consolidadas = len([c for c in consolidated.values() if c['status'] == 'CONSOLIDADO'])
    total_ambiguas = len(ambiguous)
    total_sem_resposta = len(df_result[df_result['status_aceite'] == 'SEM RESPOSTA ENCONTRADA'])
    total_emails_vazios = len(df_result[df_result['status_aceite'] == 'EMAIL VAZIO NA PLANILHA SANEADA'])
    
    print("\n" + "="*70)
    print("RESUMO FINAL DA EXECUÇÃO")
    print("="*70)
    print(f"Total de pessoas na planilha saneada:        {total_pessoas:,}")
    print(f"Total de respostas encontradas:              {total_respostas_encontradas:,}")
    print(f"  ├─ Respostas consolidadas (SIM/NAO):      {total_consolidadas:,}")
    print(f"  └─ Respostas ambíguas para revisar:        {total_ambiguas:,}")
    print(f"\nTotal de IDMCJB sem resposta encontrada:      {total_sem_resposta:,}")
    print(f"Total de e-mails vazios:                     {total_emails_vazios:,}")
    print("\n" + "="*70)
    print("ARQUIVOS GERADOS EM: saida/")
    print("="*70)
    print("1. planilha_saneada_com_aceite_por_idmcjb.csv")
    print("2. idmcjb_aceite_resumo.csv")
    print("3. respostas_ambiguas_para_revisar.csv")
    print("4. idmcjb_sem_resposta_encontrada.csv")
    print("5. todas_respostas_encontradas_por_email.csv")
    print("="*70 + "\n")


def main():
    """Função principal."""
    print("Iniciando processo de saneamento de dados...")
    print(f"Arquivo principal: {PLANILHA_SANEADA}")
    print(f"Pasta de arquivos antigos: {PLANILHAS_ANTIGAS_DIR}")
    
    # 1. Validar planilha_saneada.csv
    print("\n[1/5] Validando planilha_saneada.csv...")
    if not PLANILHA_SANEADA.exists():
        print(f"ERRO: {PLANILHA_SANEADA} não encontrada")
        return
    
    df_saneada, encoding, delimiter = read_csv_flexible(PLANILHA_SANEADA)
    df_saneada = validate_planilha_saneada(df_saneada)
    
    if df_saneada is None:
        print("Validação falhou. Interrompendo.")
        return
    
    print(f"✓ Planilha saneada validada ({len(df_saneada)} registros)")
    
    # 2. Processar planilhas antigas
    print("\n[2/5] Processando planilhas antigas...")
    email_responses = process_old_spreadsheets()
    print(f"✓ {len(email_responses)} e-mails únicos encontrados")
    
    # 3. Consolidar respostas
    print("\n[3/5] Consolidando respostas...")
    consolidated, ambiguous = consolidate_responses(email_responses)
    print(f"✓ {len(consolidated)} respostas consolidadas")
    print(f"✓ {len(ambiguous)} respostas ambíguas detectadas")
    
    # 4. Mesclar com planilha_saneada
    print("\n[4/5] Mesclando com planilha_saneada.csv...")
    df_result = merge_with_planilha_saneada(df_saneada, consolidated, ambiguous, email_responses)
    print(f"✓ Dados mesclados com sucesso")
    
    # 5. Gerar arquivos de saída
    print("\n[5/5] Gerando arquivos de saída...")
    generate_output_files(df_result, df_saneada, consolidated, ambiguous)
    
    # Imprimir resumo
    print_summary(df_saneada, df_result, consolidated, ambiguous)
    
    print("\n✓ Processo concluído com sucesso!")
    print(f"Arquivos salvos em: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
