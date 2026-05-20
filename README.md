# Script de Saneamento de Dados - MCJB

Script Python que consolida dados de várias planilhas CSV antigas para preencher informações sobre aceite de notícias na planilha principal.

## 📋 Descrição

Este script realiza o saneamento de dados comparando e-mails entre:
- **Planilha principal**: `planilha_saneada.csv` (com IDMCJB)
- **Planilhas antigas**: Pasta `PLANILHAS ANTIGAS/` (com respostas sobre aceite de notícias)

O objetivo é encontrar, nas planilhas antigas, a resposta de cada pessoa à pergunta "Aceita receber notícias e informações do MCJB?" e vincular essa informação à planilha principal através do IDMCJB.

## 🚀 Como Executar

```bash
python saneamento.py
```

## 📊 Arquivos de Saída

Todos os arquivos são salvos na pasta `saida/` em formato CSV UTF-8-SIG (compatível com Excel):

### 1. **planilha_saneada_com_aceite_por_idmcjb.csv**
   - Contém TODA a planilha original com as colunas adicionadas:
     - `aceita_receber_noticias`: SIM, NAO ou vazio
     - `status_aceite`: Status da resposta (CONSOLIDADO, RESPOSTA AMBIGUA - REVISAR, SEM RESPOSTA ENCONTRADA, etc.)
     - `qtd_ocorrencias`: Quantas vezes o e-mail apareceu nas planilhas antigas
     - `arquivos_origem`: Quais arquivos continham o e-mail
     - `detalhe_origem`: Detalhes completos de cada ocorrência

### 2. **idmcjb_aceite_resumo.csv**
   - Resumo simplificado com apenas as colunas essenciais:
     - IDMCJB
     - email
     - aceita_receber_noticias
     - status_aceite

### 3. **respostas_ambiguas_para_revisar.csv**
   - Lista de pessoas com respostas CONFLITANTES (apareceram com SIM e NAO em diferentes planilhas)
   - Colunas:
     - IDMCJB
     - email
     - respostas_conflitantes (ex: "SIM | NAO")
     - qtd_ocorrencias
     - arquivos_origem
     - detalhe_origem
   - **Ação**: Revisar manualmente e corrigir na planilha principal

### 4. **idmcjb_sem_resposta_encontrada.csv**
   - Lista de pessoas cujo e-mail NÃO foi encontrado em nenhuma planilha antiga
   - Colunas:
     - IDMCJB
     - email
     - status_aceite

### 5. **todas_respostas_encontradas_por_email.csv**
   - Consolidação de todas as respostas encontradas (sem as linhas sem resposta)
   - Agrupa por e-mail (não por IDMCJB)
   - Útil para análise e conferência

## 🔍 Regras de Processamento

### Normalização de E-mails
- Remove espaços em branco
- Converte para minúsculas
- Detecta automaticamente colunas com nomes: email, e-mail, e mail, email principal

### Normalização de Respostas
Todas as respostas são normalizadas para: **SIM**, **NAO** ou **vazio**

**Valores considerados SIM:**
- SIM, S, YES, TRUE, VERDADEIRO, 1, ACEITO, ACEITA, AUTORIZO, OK

**Valores considerados NAO:**
- NAO, NÃO, N, NO, FALSE, FALSO, 0, NAO ACEITO, NÃO ACEITO, NAO AUTORIZO, NÃO AUTORIZO

### Consolidação de Respostas
- **Mesma resposta múltiplas vezes**: Consolida como CONSOLIDADO
- **Respostas conflitantes**: Marca como RESPOSTA AMBIGUA - REVISAR
- **Não encontrado**: Marca como SEM RESPOSTA ENCONTRADA
- **E-mail vazio**: Marca como EMAIL VAZIO NA PLANILHA SANEADA

### Detecção Automática de Colunas
- **Coluna de e-mail**: Detecta automaticamente nomes variados
- **Coluna de aceite**: Procura por palavras-chave como "aceita", "receber", "notícias", "newsletter", etc.

### Compatibilidade de Delimitadores
Detecta automaticamente:
- Separador por vírgula (,)
- Separador por ponto-e-vírgula (;)
- Separador por tabulação (\t)

### Compatibilidade de Encoding
Tenta:
- UTF-8
- Latin1

## 📈 Resumo da Execução

Ao final, o script imprime um resumo com:
```
Total de pessoas na planilha saneada:        X
Total de respostas encontradas:              X
  ├─ Respostas consolidadas (SIM/NAO):      X
  └─ Respostas ambíguas para revisar:        X

Total de IDMCJB sem resposta encontrada:      X
Total de e-mails vazios:                     X
```

## ⚠️ Alertas e Tratamento de Erros

1. **E-mails duplicados na planilha saneada**: O script mantém o primeiro registro
2. **IDMCJB duplicados na planilha saneada**: O script mantém o primeiro registro
3. **Respostas ambíguas**: Gera arquivo separado para revisão manual
4. **E-mails não encontrados**: Registra no arquivo idmcjb_sem_resposta_encontrada.csv

## 🛠️ Requisitos

- Python 3.6+
- pandas

## 📦 Instalação

```bash
pip install pandas
```

## 📁 Estrutura Esperada

```
Saneamento Nexus/
├── saneamento.py
├── planilha_saneada.csv
├── PLANILHAS ANTIGAS/
│   ├── _Inscrições em Atividades - ESCOLA DE SUSTENTABILIDADE (respostas) - Respostas ao formulário 1.csv
│   ├── _Inscrições em Atividades - OIKOS CULTURAL (respostas) - Respostas ao formulário 1.csv
│   ├── Atividades - OIKOS_ HORTA E COZINHA NATURAL (respostas) - Respostas ao formulário 1.csv
│   ├── Escola de Empreendedorismo - Inscrição de Oficinas e Palestras (respostas) - Respostas ao formulário 1.csv
│   ├── Inscrições em Atividades - 2ª ed. do OCT (respostas) - Respostas ao formulário 1.csv
│   ├── Inscrições em Atividades - ARTE RECICLADA (respostas) - Respostas ao formulário 1.csv
│   ├── Inscrições em Atividades - OIKOS CULTURA E TURISMO (respostas) - Respostas ao formulário 1.csv
│   └── PALESTRAS - ESCOLA DE EMPREENDEDORISMO (respostas) - Respostas ao formulário 1.csv
└── saida/
    ├── planilha_saneada_com_aceite_por_idmcjb.csv
    ├── idmcjb_aceite_resumo.csv
    ├── respostas_ambiguas_para_revisar.csv
    ├── idmcjb_sem_resposta_encontrada.csv
    └── todas_respostas_encontradas_por_email.csv
```

## 🔄 Próximos Passos Recomendados

1. **Revisar respostas_ambiguas_para_revisar.csv**
   - Identificar conflitos nas respostas
   - Atualizar manualmente na planilha_saneada.csv se necessário

2. **Analisar idmcjb_sem_resposta_encontrada.csv**
   - Verificar se esses e-mails existem em outras fontes
   - Atualizar manualmente se possível

3. **Validar a planilha_saneada_com_aceite_por_idmcjb.csv**
   - Verificar se os dados estão corretos
   - Usar como fonte definitiva para comunicações

## 📞 Suporte

Em caso de dúvidas sobre os dados ou resultados:
1. Verifique o arquivo `respostas_ambiguas_para_revisar.csv`
2. Verifique o arquivo `detalhe_origem` para rastrear a origem das respostas
3. Verifique os nomes das colunas nas planilhas antigas

---
**Versão**: 1.0  
**Última atualização**: 20/05/2026
