"""Cor característica de cada clube, para gráficos (matplotlib e painel). Clubes sem cor definida usam cinza."""

CORES = {
    "Palmeiras": "#006437", "Flamengo": "#C3281E", "Corinthians": "#111111", "Sao Paulo": "#D71920",
    "Santos": "#3A3A3A", "Gremio": "#0D80BF", "Internacional": "#E30613", "Cruzeiro": "#003DA5",
    "Atletico-MG": "#555555", "Fluminense": "#8B1538", "Botafogo-RJ": "#2B2B2B", "Vasco": "#4A4A4A",
    "Athletico-PR": "#B0101E", "Bahia": "#0068B3", "Fortaleza": "#0055A4", "Ceara": "#262626",
    "Sport": "#E2001A", "Vitoria": "#C8102E", "Bragantino": "#E4002B", "Coritiba": "#00544D",
    "Goias": "#006B3F", "Cuiaba": "#E3B505", "Juventude": "#00843D", "America-MG": "#00843D",
    "Chapecoense": "#009A44", "Atletico-GO": "#D0021B", "Mirassol": "#E8B800", "Remo": "#00205B",
    "Avai": "#0055A4", "Figueirense": "#1E1E1E", "Criciuma": "#E5C100", "Nautico": "#C4161C",
    "Santa Cruz": "#B71C1C", "Parana": "#0033A0", "Ponte Preta": "#1B1B1B", "Portuguesa": "#C8102E",
    "Guarani": "#007A33", "CSA": "#0047AB", "Joinville": "#C8102E",
}
CINZA = "#A8A8A8"


def cor(clube: str) -> str:
    return CORES.get(clube, CINZA)
