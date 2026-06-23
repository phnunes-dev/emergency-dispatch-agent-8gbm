# agente_despacho_v2.py
# Sistema Autônomo de Despacho - 8º GBM (Campinho)
# Sem inputs manuais. Clima + Trânsito automáticos.

import os
import json
from datetime import datetime
from groq import Groq
import requests
from dotenv import load_dotenv

diretorio_atual = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(diretorio_atual, ".env"))

# ─────────────────────────────────────────────
# PARTE 0: DADOS GEOGRÁFICOS FIXOS
# ─────────────────────────────────────────────

QUARTEL_8GBM = {
    "nome": "8º GBM Campinho",
    "lat": -22.8841,
    "lng": -43.3489,
    "endereco": "Rua Domingos Lopes, 336 - Campinho"
}

FROTA_8GBM = {
    "ABT": 50.0,
    "ABS": 60.0,
    "ABSL": 55.0,
    "ASE": 65.0,
    "AR": 70.0
}

# ─────────────────────────────────────────────
# PARTE A: BUSCA DE CLIMA (OpenMeteo - sem API key)
# ─────────────────────────────────────────────

def buscar_clima_atual(latitude: float, longitude: float) -> dict:
    """Busca clima em tempo real via OpenMeteo (gratuito)."""
    try:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,weather_code,is_day,precipitation,wind_speed_10m",
            "timezone": "America/Sao_Paulo"
        }
        resp = requests.get(url, params=params, timeout=5)
        dados = resp.json()
        
        clima_atual = dados["current"]
        temp = clima_atual["temperature_2m"]
        precip = clima_atual["precipitation"]
        vento = clima_atual["wind_speed_10m"]
        
        chuva = "Chuva pesada" if precip > 2 else "Chuva leve" if precip > 0.5 else "Limpo"
        
        return {
            "temperatura": temp,
            "precipitation": precip,
            "condicao": chuva,
            "vento_kmh": vento
        }
    except Exception as e:
        # Contingência caso o quartel fique sem internet
        return {"temperatura": 25, "precipitation": 0, "condicao": "Limpo", "erro": str(e)}

# ─────────────────────────────────────────────
# PARTE B: LÓGICA DE TRÂNSITO INTELIGENTE CORRIGIDA
# ─────────────────────────────────────────────

def analisar_transito_por_horario() -> str:
    """
    Analisa trânsito baseado na hora e minuto atual convertidos em valor decimal.
    Exemplo: 06:30 vira 6.5. Isso corrige o bug das horas inteiras.
    """
    agora = datetime.now()
    # Converte horas e minutos para float decimal (ex: 16h30 -> 16.5)
    hora_decimal = agora.hour + agora.minute / 60.0
    
    # Picos de trânsito no Rio de Janeiro:
    if 6.5 <= hora_decimal < 9.5:
        return "Pico matinal (40% do tráfego máximo)"
    elif 9.5 <= hora_decimal < 11.0:
        return "Pós-pico (20% do tráfego)"
    elif 11.0 <= hora_decimal < 13.0:
        return "Moderado (30% do tráfego)"
    elif 13.0 <= hora_decimal < 16.0:
        return "Vespertino (25% do tráfego)"
    elif 16.0 <= hora_decimal < 19.5:
        return "Pico vespertino (50% do tráfego maximum)"
    else:
        return "Livre (10% do tráfego)"

def calcular_fator_transito(condicao_transito: str) -> float:
    """Converte análise de trânsito em fator multiplicador."""
    if "Pico vespertino" in condicao_transito or "Pico matinal" in condicao_transito:
        return 0.50  # Reduz velocidade em 50%
    elif "Moderado" in condicao_transito or "Vespertino" in condicao_transito:
        return 0.70  # Reduz em 30%
    elif "Pós-pico" in condicao_transito:
        return 0.85  # Reduz em 15%
    else:
        return 1.0   # Livre (sem redução)

# ─────────────────────────────────────────────
# PARTE C: CÁLCULO DE TEMPO (com modificadores)
# ─────────────────────────────────────────────

def calcular_tempo_chegada_realista(
    distancia_km: float,
    viatura: str,
    condicao_clima: str,
    fator_transito: float
) -> dict:
    viatura_UP = viatura.upper().strip()
    velocidade_base = FROTA_8GBM.get(viatura_UP, 55.0)
    
    # Modificador de clima
    fator_clima = 0.8 if "Chuva" in condicao_clima else 1.0
    
    # Velocidade final aplicando todos os fatores
    velocidade_real = velocidade_base * fator_clima * fator_transito
    
    tempo_horas = distancia_km / velocidade_real
    tempo_minutos = tempo_horas * 60
    
    return {
        "viatura": viatura_UP,
        "distancia_km": distancia_km,
        "velocidade_base_kmh": velocidade_base,
        "fator_clima": round(fator_clima, 2),
        "fator_transito": round(fator_transito, 2),
        "velocidade_real_kmh": round(velocidade_real, 1),
        "tempo_minutos": round(tempo_minutos, 1)
    }

# ─────────────────────────────────────────────
# PARTE D: SYSTEM PROMPT AJUSTADO
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """
Você é o Agente de Inteligência de Despacho Operacional do 8º GBM (Campinho - CBMERJ).
Sua missão é receber a descrição do evento, definir o trem de socorro ideal e estimar a distância real de rodagem por ruas.

Origem Fixa: Rua Domingos Lopes, 336 (Campinho).

Instruções Geográficas Críticas:
- NUNCA use cálculo em linha reta (raio).
- Shopping Madureira fica no mesmo bairro (Madureira/Campinho), trajeto muito curto. Estime entre 1.5 km a 3.0 km no máximo, dependendo das conversões locais.
- Região da Taquara/Jacarepaguá: Considere o deslocamento real por vias de escoamento (ex: Estrada do Catonho ou Largo do Tanque).

Diretrizes Estritas de Seleção (Doutrina CBMERJ):
1. INCÊNDIO SEM VÍTIMAS: ABT + AR
2. INCÊNDIO COM VÍTIMAS: ABT + AR + ABS + ASE
3. SALVAMENTO PADRÃO/PESADO: ABS + AR
4. SALVAMENTO RÁPIDO/ESPAÇO RESTRITO: ABSL + AR
5. APH (Atendimento Pré-Hospitalar) / AMBULÂNCIA PURA: ASE APENAS

Sua resposta deve ser EXCLUSIVAMENTE um objeto JSON válido, sem qualquer texto extra antes ou depois.

Formato de Saída (JSON):
{
    "tipo_ocorrencia": "Resumo técnico da natureza",
    "rota_vias_principais": "Avenidas/ruas principais recomendadas para a rota física",
    "distancia_rodagem_km": 2.5,
    "viaturas_despachadas": ["ABT", "AR"],
    "justificativa_operacional": "Motivo técnico da seleção"
}
"""

# ─────────────────────────────────────────────
# PARTE E: LOOP PRINCIPAL (autônomo)
# ─────────────────────────────────────────────

def main():
    client = Groq()

    print("\n" + "=" * 65)
    print("  SISTEMA AUTÔNOMO DE DESPACHO - 8º GBM CAMPINHO")
    print("  Sem inputs manuais. Clima e trânsito automáticos.")
    print("=" * 65)

    while True:
        print("\n" + "-" * 65)
        relato = input("📡 Relato do Comandante (or 'sair'): ").strip()
        
        if relato.lower() == "sair":
            print("\n✓ Encerrando sistema. Bom descanso!\n")
            break
        
        if not relato:
            continue

        print("\n[⏳ Processando...]")

        # Busca clima em TEMPO REAL
        dados_clima = buscar_clima_atual(QUARTEL_8GBM["lat"], QUARTEL_8GBM["lng"])
        
        # Analisa trânsito por HORÁRIO DECIMAL
        status_transito = analisar_transito_por_horario()
        fator_transito = calcular_fator_transito(status_transito)

        # Monta prompt injetando o contexto ambiental capturado automaticamente
        prompt_contextualizado = f"""
Relato do Sinistro: {relato}

Contexto Ambiental (Capturado em tempo real):
- Condição Climática: {dados_clima['condicao']}
- Status de Trânsito: {status_transito}

Baseado nas diretrizes, monte o JSON de despacho com a distância asfáltica real.
"""

        try:
            resposta = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt_contextualizado}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )

            texto_ia = resposta.choices[0].message.content
            dados_ia = json.loads(texto_ia)

            distancia = float(dados_ia.get("distancia_rodagem_km", 2.5))
            viaturas = dados_ia.get("viaturas_despachadas", [])

            print("\n" + "=" * 65)
            print("              ORDEM DE DESPACHO EMITIDA - 8º GBM")
            print("=" * 65)
            print(f"📌 NATUREZA     : {dados_ia['tipo_ocorrencia']}")
            print(f"🛣️  ROTA         : {dados_ia['rota_vias_principais']}")
            print(f"📏 DISTÂNCIA    : {distancia} km")
            print(f"💡 JUSTIFICATIVA: {dados_ia['justificativa_operacional']}")
            print("-" * 65)
            print("⏱️  TEMPO ESTIMADO DE CHEGADA (TEA) - REALÍSTICO:")
            print("-" * 65)

            for viatura in viaturas:
                resultado = calcular_tempo_chegada_realista(
                    distancia,
                    viatura,
                    dados_clima["condicao"],
                    fator_transito
                )
                
                print(f"\n   [{resultado['viatura']}]")
                print(f"     • Vel. Base      : {resultado['velocidade_base_kmh']} km/h")
                print(f"     • Fator Clima    : {resultado['fator_clima']}x ({'REDUZIDO' if resultado['fator_clima'] < 1 else 'normal'})")
                print(f"     • Fator Trânsito : {resultado['fator_transito']}x")
                print(f"     • Vel. Real      : {resultado['velocidade_real_kmh']} km/h")
                print(f"     ➜ CHEGADA EM    : {resultado['tempo_minutos']} minutos")

            print("\n" + "=" * 65)
            print(f"🌡️  CONTEXTO REAL: {dados_clima['condicao']} | {status_transito}")
            print("=" * 65 + "\n")

        except Exception as e:
            print(f"\n❌ Erro no processamento técnico: {e}")

if __name__ == "__main__":
    main()