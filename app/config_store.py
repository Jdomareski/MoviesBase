from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

DurationFormat = Literal["minutes", "hours_minutes"]
SkinMode = Literal["dark", "light", "system"]
FavoriteTreeMode = Literal[
    "genero_localizacao",
    "localizacao_genero",
    "localizacao_genero_letra",
]


@dataclass
class FoldersConfig:
    images_dir: str = "A:/Movie Collector/Images"
    thumbnails_dir: str = "A:/Movie Collector/Thumbnails"
    list_item_images_dir: str = "A:/Movie Collector/Images/Listitemimages"
    backup_dir: str = "A:/Movie Collector/Backups"
    templates_dir: str = "A:/Movie Collector/Templates"
    settings_dir: str = "A:/Movie Collector"
    verify_image_paths_on_load: bool = False


@dataclass
class PrefillConfig:
    localizacao: str = "Novo"
    formato: str = "MKV"
    visto: bool = True
    set_acquisition_date_on_insert: bool = True


@dataclass
class AppConfig:
    skin: SkinMode = "dark"
    font_family: str = "Segoe UI"
    favorite_tree: FavoriteTreeMode = "localizacao_genero_letra"
    show_alphabet_bar: bool = True
    duration_format: DurationFormat = "hours_minutes"
    show_list_checkboxes: bool = True
    confirm_remove: bool = True
    confirm_cancel_edit: bool = True
    follow_edited_movie: bool = True
    open_trailers_in_browser: bool = True
    field_aliases: dict[str, str] = field(default_factory=dict)
    folders: FoldersConfig = field(default_factory=FoldersConfig)
    prefill: PrefillConfig = field(default_factory=PrefillConfig)


class ConfigStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.config = AppConfig()

    def load(self) -> AppConfig:
        if not self.path.exists():
            self.save()
            return self.config

        raw = json.loads(self.path.read_text(encoding="utf-8"))
        folders = FoldersConfig(**{
            k: v for k, v in raw.get("folders", {}).items()
            if k in FoldersConfig.__dataclass_fields__
        })
        prefill = PrefillConfig(**{
            k: v for k, v in raw.get("prefill", {}).items()
            if k in PrefillConfig.__dataclass_fields__
        })

        base_kwargs = {
            k: v for k, v in raw.items()
            if k in AppConfig.__dataclass_fields__ and k not in {"folders", "prefill"}
        }
        self.config = AppConfig(folders=folders, prefill=prefill, **base_kwargs)
        self.config.font_family = "Segoe UI"
        self.config.open_trailers_in_browser = True
        return self.config

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(self.config)
        payload["font_family"] = "Segoe UI"
        payload["open_trailers_in_browser"] = True
        self.path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )