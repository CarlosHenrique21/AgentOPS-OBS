import asyncio
from metagpt.roles.di.data_interpreter import DataInterpreter
import os
from dotenv import load_dotenv
import agentops
from agentops.sdk.decorators import session

load_dotenv()

API_KEY = os.getenv('AGENTOPS_API_KEY')

# agentops.init(API_KEY)  # documentação: importar agentops e chamar init():contentReference[oaicite:3]{index=3}

agentops.init(API_KEY)
async def main():
    di = DataInterpreter()
    await di.run("Run data analysis on sklearn Iris dataset, include a plot")

asyncio.run(main())

# async def run_intepreter(prompt: str) -> None:
#     di = DataInterpreter()
#     result = await di.run(prompt)
#     print(result)

# def main() -> None:
#     requirement = "Obtenha os dados de preços de fechamento das ações da NVIDIA (NVDA) dos últimos 5 anos no Yahoo Finance. Calcule estatísticas resumo (média, mediana, desvio‑padrão) e analise tendências e anomalias ao longo do tempo (por exemplo, com médias móveis). Faça um gráfico da análise. Separe 20% dos dados para validação, treine um modelo preditivo e reporte a acurácia da validação, mostrando os resultados de previsão em um gráfico comparativo"
#     asyncio.run(run_intepreter(requirement))
#     agentops.end_session('Success')  # encerra a sessão e envia os dados ao dashboard

# if __name__ == "__main__":
#     main()
