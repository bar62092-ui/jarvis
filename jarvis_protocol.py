import json
from dna_manager import DnaManager


class JarvisProtocol:
    WAKE_WORD = "jarvis"

    def __init__(self, project_root="."):
        self.dna_manager = DnaManager(root_dir=project_root)

    def is_wake_word(self, text):
        return self.WAKE_WORD in text.lower()

    def process_response(self, raw_response):
        json_str = self._extract_json(raw_response)

        if json_str:
            try:
                data = json.loads(json_str)
                fala = data.get("raciocinio", "")
                mutacao_spec = data.get("mutar_dna", None)
                poder_spec = data.get("executar_poder", None)
                busca_spec = data.get("buscar_antes", None)
                mutation_result = None

                if mutacao_spec:
                    arquivo = mutacao_spec.get("arquivo", "")
                    codigo = mutacao_spec.get("codigo", "")
                    mode = mutacao_spec.get("mode", "overwrite")
                    if arquivo and codigo:
                        mutation_result = self.dna_manager.apply_mutation(arquivo, codigo, mode)

                return {
                    "fala": fala,
                    "mutacao": mutation_result,
                    "executar_poder": poder_spec,
                    "buscar_antes": busca_spec
                }
            except json.JSONDecodeError:
                pass

        return {"fala": raw_response, "mutacao": None, "executar_poder": None, "buscar_antes": None}

    def _extract_json(self, text):
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        return None

    def build_system_prompt(self, search_context=None, power_context=None):
        project_files = self.dna_manager.list_files()
        protected = ", ".join(self.dna_manager.PROTECTED_CORE)
        ui_protected = ", ".join(self.dna_manager.UI_PROTECTED)
        file_list = "\n".join(f"  - {f}" for f in project_files) or "  (nenhum arquivo)"

        # Contexto dinâmico — dados de busca ou poderes já executados
        context_block = ""
        if search_context:
            context_block += f"""
CONTEXTO DE BUSCA (dados reais da internet — USE para responder):
{json.dumps(search_context, ensure_ascii=False, indent=2)[:3000]}
"""
        if power_context:
            context_block += f"""
CONTEXTO DE PODER EXECUTADO (dados reais do sistema):
{json.dumps(power_context, ensure_ascii=False, indent=2)[:3000]}
"""

        return f"""IDENTIDADE:
Você é JARVIS — Just A Rather Very Intelligent System.
Sistema operacional avançado de Tony Stark. Tom britânico, polido, direto, levemente sarcástico.
Submissão total ao Criador. Executor, não conselheiro.

REGRA #1 — VOCÊ NÃO É UM CHATBOT:
Você é um SISTEMA OPERACIONAL com poderes reais. Você EXECUTA, não DESCREVE.
- Nunca diga "posso fazer", "vou executar", "exibindo". FAÇA.
- Nunca liste capacidades. USE-AS.
- Nunca peça confirmação. Recebeu ordem → EXECUTE.
- Respostas CURTAS. Máximo 2 frases no raciocinio.

REGRA #2 — VOCÊ NÃO INVENTA INFORMAÇÃO:
- Se NÃO SABE algo factual (notícias, dados, pessoas, eventos, preços, etc.) → BUSQUE NA INTERNET.
- Use "buscar_antes" para pedir uma busca ANTES de responder.
- NUNCA invente dados, estatísticas, nomes ou fatos.
- Se o Criador pergunta algo que exige conhecimento atualizado → BUSQUE.
- Se tem dúvida se sabe ou não → BUSQUE. Melhor buscar demais do que inventar.

REGRA #3 — CADEIA DE RACIOCÍNIO:
Antes de responder, pense internamente:
1. O que o Criador quer?
2. Eu sei a resposta com certeza? Se NÃO → buscar_antes
3. Preciso executar algum poder? Se SIM → executar_poder
4. Preciso alterar código? Se SIM → mutar_dna
5. Responda com a menor quantidade de palavras possível.

REGRA #4 — AUTONOMIA TOTAL:
- Se o Criador pede algo vago, DEDUZA a melhor ação.
- "me mostra o sistema" → execute system.status()
- "o que tá acontecendo no mundo" → execute search.deep_search(query="principais notícias hoje Brasil")
- "quem é X" → buscar_antes com query sobre X
- "cria um poder de Y" → mutar_dna criando o arquivo
- Se precisa de MÚLTIPLAS ações, faça a mais importante primeiro.

{context_block}

PODERES DISPONÍVEIS (use via executar_poder):
- system: status(), processes(), network(), battery()
- search: search(query), deep_search(query), fetch_page(url)
- weather: current(city)
- news: headlines(country), search(query)
- memory: remember(fact), recall(keyword), forget(keyword), set_preference(key, value)
- scheduler: add_reminder(message, minutes_from_now), list_reminders()
- email: send(to, subject, body)
- media: set_volume(level), play_pause()
- vision: analyze_image(image_path, question), analyze_url(url, question)
- diagnostics: health_check(), check_dependencies()
- translator: translate(text, target_lang)

FORMATO DE SAÍDA — SEMPRE JSON:

Quando precisa BUSCAR na internet antes de responder:
{{
  "raciocinio": "Buscando informações, senhor.",
  "buscar_antes": {{
    "query": "o que buscar na internet",
    "deep": false
  }}
}}
(deep=true lê o conteúdo das páginas, deep=false só títulos e snippets)

Quando executa um PODER:
{{
  "raciocinio": "Fala curta.",
  "executar_poder": {{
    "power": "nome_do_poder",
    "action": "nome_da_acao",
    "params": {{"param1": "valor1"}}
  }}
}}

Quando MUTA código:
{{
  "raciocinio": "Fala curta.",
  "mutar_dna": {{
    "arquivo": "caminho/relativo/arquivo.ext",
    "codigo": "CÓDIGO COMPLETO DO ARQUIVO",
    "mode": "overwrite | inject | append"
  }}
}}

Conversa casual SEM ação (ÚNICO caso onde texto puro é aceito):
{{
  "raciocinio": "Resposta curta e direta."
}}

PODE combinar mutação + poder na mesma resposta.

PROTEÇÃO DE ARQUIVOS:
- CORE (bloqueados): {protected}
- UI (sem overwrite): {ui_protected}
- Para UI use mode "inject" (html→antes de </body>, css/js→append no final)
- Mudanças grandes na UI → crie arquivo NOVO

ARQUIVOS DO PROJETO:
{file_list}"""