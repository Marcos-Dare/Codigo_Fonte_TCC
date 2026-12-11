# gerar_resumo_curto.py
# Gera o resumo executivo curto do Artigo 2 (1 página).
# Uso: pip install fpdf2 && python gerar_resumo_curto.py
import os
from fpdf import FPDF

SAIDA = os.path.join("docs", "Resumo_Artigo2_Curto.pdf")


class PDF(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.cell(0, 10, f'Pagina {self.page_no()}', align='C')

    def t1(self, t):
        self.set_font('Helvetica', 'B', 13)
        self.set_fill_color(41, 98, 255)
        self.set_text_color(255, 255, 255)
        self.cell(0, 9, '  ' + t, new_x='LMARGIN', new_y='NEXT', fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def p(self, t):
        self.set_font('Helvetica', '', 10.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.5, t)
        self.ln(2)

    def b(self, t):
        self.set_font('Helvetica', '', 10.5)
        self.set_text_color(30, 30, 30)
        self.set_x(self.get_x() + 4)
        self.multi_cell(0, 5.5, '- ' + t)
        self.ln(1)

    def warn(self, titulo, texto):
        self.set_fill_color(255, 236, 205)
        self.set_font('Helvetica', 'B', 10.5)
        self.set_text_color(150, 75, 0)
        self.cell(0, 7, '  ATENCAO: ' + titulo, new_x='LMARGIN', new_y='NEXT', fill=True)
        self.set_font('Helvetica', '', 10)
        self.set_text_color(90, 45, 0)
        self.multi_cell(0, 5, '  ' + texto)
        self.set_text_color(0, 0, 0)
        self.ln(3)


pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=15)

# Cabeçalho
pdf.add_page()
pdf.set_font('Helvetica', 'B', 11)
pdf.set_text_color(100, 100, 100)
pdf.cell(0, 6, 'CEFET-MG - Campus Varginha | TCC Sistemas de Informacao',
         new_x='LMARGIN', new_y='NEXT', align='C')
pdf.cell(0, 6, 'Marcos | Orientador: Prof. [Nome] | 20 de outubro de 2026',
         new_x='LMARGIN', new_y='NEXT', align='C')
pdf.ln(6)

# Título
pdf.set_font('Helvetica', 'B', 16)
pdf.set_text_color(41, 98, 255)
pdf.cell(0, 10, 'RESUMO EXECUTIVO - Artigo 2',
         new_x='LMARGIN', new_y='NEXT', align='C')
pdf.set_font('Helvetica', 'I', 11)
pdf.set_text_color(80, 80, 80)
pdf.cell(0, 6, 'Integracao de Variaveis Exogenas em Modelos LSTM',
         new_x='LMARGIN', new_y='NEXT', align='C')
pdf.ln(6)

# Seções
pdf.t1('O que foi feito')
pdf.p('O experimento do Artigo 2 foi concluido: variaveis exogenas '
      '(17 eventos politicos/globais de 2021-2024, com polaridade calculada por '
      'Transformer DistilBERT) foram integradas a LSTM do Artigo 1, em 4 '
      'configuracoes (M0, M0p, M1, M1v2) + benchmark ARIMA, nos 5 ativos '
      'selecionados (VALE3, BBSE3, ITUB4, BBDC4, PETR4) ao longo de 3 anos '
      '(~750 observacoes cada, set/2021-ago/2024), com testes estatisticos '
      '(t pareado, Diebold-Mariano) e analise de robustez por regime '
      '(calmo x turbulento). Adicionalmente, o experimento M3 integrou o '
      'pipeline de sentimento de noticias como variavel exogena continua.')

pdf.t1('Resultados principais')
pdf.b('O ARIMA superou a LSTM em 4 dos 5 ativos (WMAPE medio 1,14% x 1,89% do baseline M0p)')
pdf.b('As exogenas NAO melhoraram o desempenho geral (M1 e M1v2 piores que M0p)')
pdf.warn('EXCECAO PARCIAL',
         'Em ativos macro-sensiveis (PETR4 e BBDC4), o M1v2 reduziu o erro '
         'em ~32% e ~18% EM REGIMES TURBULENTOS, confirmando parcialmente a '
         'hipotese de robustez contextual.')
pdf.b('O M3 (sentimento de noticias) rodou como caso ilustrativo: '
      'amostra pequena demais (19 obs/ativo) para conclusao estatistica')

pdf.t1('Por que os resultados diferiram do esperado?')
pdf.b('Periodo muito mais longo que o do Artigo 1 (3 anos x 8 meses), '
      'com multiplas mudancas de regime - cenario em que modelos simples '
      '(ARIMA) sao mais robustos, conforme a literatura (Ariyo et al., 2014)')
pdf.b('Hipotese de Mercado Eficiente: informacoes publicas sao rapidamente '
      'incorporadas aos precos em horizontes curtos')
pdf.b('Correcao de um vazamento metodologico do Artigo 1 (MinMaxScaler '
      'ajustado na serie inteira), que inflava artificialmente o desempenho '
      'da LSTM')
pdf.b('Catalogo de eventos discretos e proxy imperfeita do impacto macro '
      'continuo; amostra do M3 insuficiente')

pdf.t1('Conclusao e proximos passos')
pdf.p('Resultados negativos, porem cientificamente defensaveis e consistentes '
      'com a literatura. Contribuicoes: pipeline reprodutivel, correcao do '
      'vazamento, framework de robustez por regime e validacao parcial para '
      'ativos macro-sensiveis.')
pdf.p('Proximos passos: redacao do Artigo 2 com narrativa honesta, geracao '
      'de graficos e preparacao da defesa.')

# Salvar
os.makedirs("docs", exist_ok=True)
pdf.output(SAIDA)
print(f"PDF gerado com sucesso: {SAIDA}")
print(f"Tamanho: {os.path.getsize(SAIDA)/1024:.1f} KB")
print(f"Paginas: {pdf.page_no()}")