from __future__ import annotations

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

    # 1. Arquivo / Ficheiro
    file_menu: QMenu = bar.addMenu("&Arquivo")
    act_new = QAction("Nova Base", window)
    act_new.triggered.connect(cb.new_db)
    file_menu.addAction(act_new)

    act_open = QAction("Abrir Base...", window)
    act_open.triggered.connect(cb.open_db)
    file_menu.addAction(act_open)

    act_save = QAction("Guardar (com cópia de segurança)", window)
    act_save.setShortcut(QKeySequence("Ctrl+S"))
    act_save.triggered.connect(cb.save_db)
    file_menu.addAction(act_save)

    act_save_as = QAction("Guardar Como...", window)
    act_save_as.triggered.connect(cb.save_db_as)
    file_menu.addAction(act_save_as)

    file_menu.addSeparator()
    for disabled_label in ("Importar de... (pendente)", "Exportar... (pendente)"):
        act = QAction(disabled_label, window)
        act.setEnabled(False)
        file_menu.addAction(act)

    file_menu.addSeparator()
    act_exit = QAction("Sair", window)
    act_exit.triggered.connect(cb.exit_app)
    file_menu.addAction(act_exit)

    # 2. Editar (enxuto; Editar/Apagar ficam no menu de contexto)
    edit_menu: QMenu = bar.addMenu("&Editar")
    act_picklists = QAction("Gerir Listas...", window)
    act_picklists.triggered.connect(cb.open_picklists)
    edit_menu.addAction(act_picklists)

    # Reserva do atalho Ins para automação / inserção rápida
    ins_shortcut = QShortcut(QKeySequence("Ins"), window)
    ins_shortcut.activated.connect(cb.add_movie_shortcut)

    # 3. Vista
    view_menu: QMenu = bar.addMenu("&Vista")
    fav_menu = view_menu.addMenu("Favoritos")
    fav_group = QActionGroup(window)
    fav_group.setExclusive(True)
    for key, label in [
        ("genero_localizacao", "Género / Localização"),
        ("localizacao_genero", "Localização / Género"),
        ("localizacao_genero_letra", "Localização / Género / Primeira Letra"),
    ]:
        act = QAction(label, window)
        act.setCheckable(True)
        act.setChecked(current_tree == key)
        act.triggered.connect(lambda _checked=False, k=key: cb.set_favorite_tree(k))
        fav_group.addAction(act)
        fav_menu.addAction(act)

    act_alpha = QAction("Ocultar Barra Alfabética", window)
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
        act.triggered.connect(lambda _checked=False, s=key: cb.set_skin(s))
        skin_group.addAction(act)
        skin_menu.addAction(act)

    f5_shortcut = QShortcut(QKeySequence("F5"), window)
    f5_shortcut.activated.connect(cb.refresh_view)

    # 4. Atualizações (ex-CLZ Core)
    updates_menu: QMenu = bar.addMenu("A&tualizações")
    for label in [
        "Atualizar Ratings/Votos IMDb — Selecionados (pendente)",
        "Atualizar Ratings/Votos IMDb — Todos (pendente)",
        "Provedores Alternativos (pendente)",
    ]:
        act = QAction(label, window)
        act.setEnabled(False)
        updates_menu.addAction(act)

    act_links = QAction("Verificar Links Quebrados...", window)
    act_links.triggered.connect(cb.check_links)
    updates_menu.addAction(act_links)

    # 5. Ferramentas
    tools_menu: QMenu = bar.addMenu("&Ferramentas")
    for disabled_label in ("Predefinições de Entrada (pendente)", "Nomes dos Campos (pendente)"):
        act = QAction(disabled_label, window)
        act.setEnabled(False)
        tools_menu.addAction(act)

    maint_menu = tools_menu.addMenu("Manutenção")
    act_relink = QAction("Atualizar Links de Imagens...", window)
    act_relink.triggered.connect(cb.maint_relink_images)
    maint_menu.addAction(act_relink)

    act_renum = QAction("Renumerar Índice...", window)
    act_renum.triggered.connect(cb.maint_renumber_index)
    maint_menu.addAction(act_renum)

    act_orphans = QAction("Órfãs em Quarentena (Simulação)...", window)
    act_orphans.triggered.connect(cb.maint_orphan_scan)
    maint_menu.addAction(act_orphans)

    act_dups = QAction("Duplicatas por Chave Composta...", window)
    act_dups.triggered.connect(cb.maint_duplicates)
    maint_menu.addAction(act_dups)

    # 6. Preferências
    prefs_menu: QMenu = bar.addMenu("&Preferências")
    act_prefs = QAction("Configurações...", window)
    act_prefs.triggered.connect(cb.open_preferences)
    prefs_menu.addAction(act_prefs)