import openai
from jarvis_protocol import JarvisProtocol


class JarvisInterface:
    """Interface de terminal do JARVIS com integração OpenAI."""

    def __init__(self, project_root=".", api_key=""):
        self.jarvis = JarvisProtocol(project_root=project_root)
        self.client = openai.OpenAI(api_key=api_key)
        self.history = []

    def ask_llm(self, user_msg):
        """Envia mensagem pro GPT e retorna a resposta."""
        system_prompt = self.jarvis.build_system_prompt()

        self.history.append({"role": "user", "content": user_msg})

        messages = [{"role": "system", "content": system_prompt}] + self.history

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.3
        )

        reply = response.choices[0].message.content
        self.history.append({"role": "assistant", "content": reply})

        return reply

    def show_header(self):
        print()
        print("=" * 55)
        print("  JARVIS DNA PROTOCOL — GOD MODE")
        print("  Diga 'Jarvis' seguido do seu comando.")
        print("  Digite 'sair' para encerrar.")
        print("=" * 55)
        print()

    def show_mutation(self, result):
        if not result:
            return
        status = result.get("status", "?")
        arquivo = result.get("arquivo", "?")
        if status == "MUTAÇÃO APLICADA":
            linhas = result.get("linhas", 0)
            tamanho = result.get("tamanho_bytes", 0)
            print(f"\n  [DNA] ✅ Mutação aplicada: {arquivo}")
            print(f"         {linhas} linhas | {tamanho} bytes")
        else:
            razao = result.get("razao", "Erro desconhecido")
            print(f"\n  [DNA] ❌ Mutação ABORTADA em {arquivo}: {razao}")

    def run(self):
        self.show_header()

        while True:
            try:
                user_input = input("Criador > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n  JARVIS desligando. Até breve, senhor.")
                break

            if user_input.lower() in ("sair", "exit", "quit"):
                print("\n  Encerrando. Foi um prazer servi-lo, senhor.")
                break

            if not user_input:
                continue

            if not self.jarvis.is_wake_word(user_input):
                print("  [Escuta] Aguardando palavra-chave 'Jarvis'...")
                continue

            print("\n  [Processando...]")

            try:
                raw = self.ask_llm(user_input)
            except Exception as e:
                print(f"\n  [ERRO] Falha na API: {e}")
                continue

            result = self.jarvis.process_response(raw)

            if result["fala"]:
                print(f"\n  JARVIS: {result['fala']}")

            self.show_mutation(result["mutacao"])
            print()