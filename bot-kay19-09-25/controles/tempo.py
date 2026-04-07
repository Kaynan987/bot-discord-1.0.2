import re

def parse_tempo(input_str: str) -> int:
    """
    Converte strings como '1d2h30m15s' em segundos.
    Suporta dias (d), horas (h), minutos (m) e segundos (s).
    Ignora maiúsculas/minúsculas e espaços extras.
    Retorna 0 se não encontrar nada válido.
    """
    input_str = input_str.lower().replace(" ", "")

    dias = horas = minutos = segundos = 0

    if match := re.search(r'(\d+)d', input_str):
        dias = int(match.group(1))
    if match := re.search(r'(\d+)h', input_str):
        horas = int(match.group(1))
    if match := re.search(r'(\d+)m', input_str):
        minutos = int(match.group(1))
    if match := re.search(r'(\d+)s', input_str):
        segundos = int(match.group(1))

    total = dias * 86400 + horas * 3600 + minutos * 60 + segundos
    return total
