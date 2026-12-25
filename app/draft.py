from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

FieldPolicy = Literal["auto_overwrite", "fill_if_empty", "manual_lock"]

DEFAULT_IMPORT_RULES: dict[str, FieldPolicy] = {
    # Campos automáticos (padrão)
    "titulo": "fill_if_empty",
    "titulo_original": "fill_if_empty",
    "ano": "fill_if_empty",
    "data_lancamento": "fill_if_empty",
    "imdb_id": "fill_if_empty",
    "tmdb_id": "fill_if_empty",
    "nota_imdb": "auto_overwrite",
    "duracao_min": "fill_if_empty",
    "sinopse": "fill_if_empty",
    "generos": "fill_if_empty",
    "elenco": "fill_if_empty",
    "equipe": "fill_if_empty",
    "links": "fill_if_empty",
    "capa_url": "fill_if_empty",
    # Campos manuais (nunca sobrescritos automaticamente)
    "index_colecao": "manual_lock",
    "localizacao": "manual_lock",
    "formatos": "manual_lock",
    "legendas": "manual_lock",
    "visto": "manual_lock",
    "data_visionamento": "manual_lock",
    "minha_avaliacao": "manual_lock",
    "notas_usuario": "manual_lock",
}


@dataclass
class FilmeDraft:
    # Identificação e metadados
    titulo: str = ""
    titulo_original: str = ""
    ano: int | None = None
    data_lancamento: str = ""
    imdb_id: str = ""
    tmdb_id: str = ""
    nota_imdb: float | None = None
    duracao_min: int | None = None
    sinopse: str = ""
    capa_url: str = ""
    caminho_capa: str = ""

    # Listas / relações
    generos: list[str] = field(default_factory=list)
    elenco: list[str] = field(default_factory=list)
    equipe: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)

    # Controle manual / coleção
    index_colecao: int | None = None
    localizacao: str = ""
    formatos: list[str] = field(default_factory=list)
    legendas: list[str] = field(default_factory=list)
    visto: bool = False
    data_visionamento: str = ""
    minha_avaliacao: float | None = None
    notas_usuario: str = ""

    # Políticas ativas para este rascunho
    rules: dict[str, FieldPolicy] = field(default_factory=lambda: dict(DEFAULT_IMPORT_RULES))

    def apply_search_payload(
        self,
        payload: dict,
        override_rules: dict[str, FieldPolicy] | None = None,
    ) -> list[str]:
        """Aplica dados vindos da busca respeitando as políticas. Retorna campos bloqueados ignorados."""
        active_rules = override_rules or self.rules
        skipped_locked: list[str] = []

        for field_name, incoming in payload.items():
            if not hasattr(self, field_name) or field_name == "rules":
                continue
            policy = active_rules.get(field_name, "fill_if_empty")
            current = getattr(self, field_name)

            if policy == "manual_lock":
                if incoming not in (None, "", []):
                    skipped_locked.append(field_name)
                continue

            if policy == "fill_if_empty":
                if current not in (None, "", []):
                    continue

            setattr(self, field_name, incoming)

        return skipped_locked