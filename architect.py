import os

class Architect:
    def __init__(self):
        self.root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def analyze_system(self):
        """Analisa a estrutura atual e sugere melhorias lógicas"""
        files = []
        for root, dirs, filenames in os.walk(self.root_dir):
            for f in filenames:
                if f.endswith('.py') or f.endswith('.html'):
                    files.append(os.path.join(root, f))
        
        # O JARVIS usa essa lista para saber o que ele pode expandir
        return f"Senhor, detectei {len(files)} arquivos no meu núcleo. Posso otimizar a comunicação entre eles ou criar novos sensores."

    def suggest_power(self, context):
        """Gera ideias baseadas no que o sistema já faz"""
        # Aqui a IA usaria o contexto para ser criativa
        return "Sugestão: Implementar um sistema de 'Auto-Reparo' que detecta erros no log e reescreve o código problemático sozinho."