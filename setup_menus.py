from pathlib import Path

menu_code = """from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QShortcut
from PySide6.QtWidgets import QMainWindow, QMenu


@dataclass
class MenuCallbacks:
    new_db: Callable[[], None]
    open_db: Callable[[], None]
    save_db: Callable[[], None]
    save_db_as: Callable[[], None]
    exit_app: Callable[[], None]
    refresh_view: Callable[[], None]
    add_movie_shortcut: Callable[[], None]
    open_picklists: Callable[[], None]
    set_favorite_tree: Callable[[str], None]
    toggle_alphabet_bar: Callable[[bool], None]
    set_skin: Callable[[str], None]
    open_preferences: Callable[[], None]
    check_links: Callable[[], None]
    maint_relink_images: Callable[[], None]
    maint_renumber_index: Callable[[], None]
    maint_orphan_scan: Callable[[], None]
    maint_duplicates: Callable[[], None]


def build_menu_bar(
    window: QMainWindow,
    cb: MenuCallbacks,
    current_skin: str,
    current_tree: str,
    alphabet_visible: bool,
) -> None:
    bar = window.menuBar()
    bar.clear()

    file_menu: QMenu = bar.addMenu("&Arquivo")
    for label, slot, shortcut in [
        ("Nova Base", cb.new_db, None),
        ("Abrir Base...", cb.open_db, None),
        ("Guardar (com copia de seguranca)", cb.save_db, "Ctrl+S"),
        ("Guardar Como...", cb.save_db_as, None),
    ]:
        act = QAction(label, window)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(slot)
        file_menu.addAction(act)

    file_menu.addSeparator()
    for disabled_label in ("Importar de... (pendente)", "Exportar... (pendente)"):
        act = QAction(disabled_label, window)
        act.setEnabled(False)
        file_menu.addAction(act)

    file_menu.addSeparator()
    act_exit = QAction("Sair", window)
    act_exit.triggered.connect(cb.exit_app)
    file_menu.addAction(act_exit)

    edit_menu: QMenu = bar.addMenu("&Editar")
    act_picklists = QAction("Gerir Listas...", window)
    act_picklists.triggered.connect(cb.open_picklists)
    edit_menu.addAction(act_picklists)

    ins_shortcut = QShortcut(QKeySequence("Ins"), window)
    ins_shortcut.activated.connect(cb.add_movie_shortcut)

    view_menu: QMenu = bar.addMenu("&Vista")
    fav_menu = view_menu.addMenu("Favoritos")
    fav_group = QActionGroup(window)
    fav_group.setExclusive(True)
    for key, label in [
        ("genero_localizacao", "Genero / Localizacao"),
        ("localizacao_genero", "Localizacao / Genero"),
        ("localizacao_genero_letra", "Localizacao / Genero / Primeira Letra"),
    ]:
        act = QAction(label, window)
        act.setCheckable(True)
        act.setChecked(current_tree == key)
        act.triggered.connect(lambda _c=False, k=key: cb.set_favorite_tree(k))
        fav_group.addAction(act)
        fav_menu.addAction(act)

    act_alpha = QAction("Ocultar Barra Alfabetica", window)
    act_alpha.setCheckable(True)
    act_alpha.setChecked(not alphabet_visible)
    act_alpha.triggered.connect(lambda checked: cb.toggle_alphabet_bar(not checked))
    view_menu.addAction(act_alpha)

    skin_menu = view_menu.addMenu("Tema")
    skin_group = QActionGroup(window)
    skin_group.setExclusive(True)
    for key, label in [("dark", "Dark"), ("light", "Light"), ("system", "System")]:
        act = QAction(label, window)
        act.setCheckable(True)
        act.setChecked(current_skin == key)
        act.triggered.connect(lambda _c=False, s=key: cb.set_skin(s))
        skin_group.addAction(act)
        skin_menu.addAction(act)

    f5_shortcut = QShortcut(QKeySequence("F5"), window)
    f5_shortcut.activated.connect(cb.refresh_view)

    updates_menu: QMenu = bar.addMenu("A&tualizacoes")
    for label in [
        "Atualizar Ratings/Votos IMDb - Selecionados (pendente)",
        "Atualizar Ratings/Votos IMDb - Todos (pendente)",
        "Provedores Alternativos (pendente)",
    ]:
        act = QAction(label, window)
        act.setEnabled(False)
        updates_menu.addAction(act)

    act_links = QAction("Verificar Links Quebrados...", window)
    act_links.triggered.connect(cb.check_links)
    updates_menu.addAction(act_links)

    tools_menu: QMenu = bar.addMenu("&Ferramentas")
    for disabled_label in ("Predefinicoes de Entrada (pendente)", "Nomes dos Campos (pendente)"):
        act = QAction(disabled_label, window)
        act.setEnabled(False)
        tools_menu.addAction(act)

    maint_menu = tools_menu.addMenu("Manutencao")
    for label, slot in [
        ("Atualizar Links de Imagens...", cb.maint_relink_images),
        ("Renumerar Indice...", cb.maint_renumber_index),
        ("Orfas em Quarentena (Simulacao)...", cb.maint_orphan_scan),
        ("Duplicatas por Chave Composta...", cb.maint_duplicates),
    ]:
        act = QAction(label, window)
        act.triggered.connect(slot)
        maint_menu.addAction(act)

    prefs_menu: QMenu = bar.addMenu("&Preferencias")
    act_prefs = QAction("Configuracoes...", window)
    act_prefs.triggered.connect(cb.open_preferences)
    prefs_menu.addAction(act_prefs)
"""

base = Path("app/ui_menus")
base.mkdir(parents=True, exist_ok=True)
(base / "__init__.py").write_text("", encoding="utf-8")
(base / "menu_bar_builder.py").write_text(menu_code, encoding="utf-8")
print("OK: app/ui_menus criado")
