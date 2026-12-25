from __future__ import annotations

import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.config_store import ConfigStore
from app.repo import FilmeRecord, FilmeRepository
from app.services.maintenance_service import MaintenanceService
from app.services.metadata_updater import MetadataUpdaterService
from app.text_formatters import format_duration
from app.ui_duplicates_dialog import DuplicatesDialog
from app.ui_menus.menu_bar_builder import MenuCallbacks, build_menu_bar
from app.ui_movie_editor import MovieEditorDialog
from app.ui_picklists import PickListsDialog
from app.ui_preferences import PreferencesDialog
from app.ui_theme import apply_skin


class MainWindow(QMainWindow):
    def __init__(self, config_store: ConfigStore, repo: FilmeRepository) -> None:
        super().__init__()
        self.config_store = config_store
        self.repo = repo
        self.cfg = config_store.config

        self.picklists: dict[str, list[str]] = {
            "localizacao": ["Novo", "01 - Drama", "05 - Terror", "09 - Ficção"],
            "genero": ["Ação", "Drama", "Suspense", "Terror", "Ficção"],
            "formato": ["MKV", "MP4", "Blu-ray", "DVD"],
        }

        self.current_path_filter: tuple[str, ...] = ()
        self.current_letter_filter: str = "TODOS"
        self.current_records: list[FilmeRecord] = []

        self.setWindowTitle("Movie Collector")
        self.resize(1360, 820)

        self._build_ui()
        self._rebuild_menus()
        self.refresh_all()

    def _build_ui(self) -> None:
        root = QWidget(self)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(6, 6, 6, 6)
        root_layout.setSpacing(6)

        self.alpha_bar = QWidget(root)
        alpha_layout = QHBoxLayout(self.alpha_bar)
        alpha_layout.setContentsMargins(0, 0, 0, 0)
        alpha_layout.setSpacing(2)

        self.alpha_buttons: dict[str, QPushButton] = {}
        buckets = ["TODOS", "#"] + [chr(c) for c in range(ord("A"), ord("Z") + 1)]
        for bucket in buckets:
            btn = QPushButton(bucket, self.alpha_bar)
            btn.setCheckable(True)
            btn.setMinimumWidth(34)
            btn.clicked.connect(lambda _checked=False, b=bucket: self._on_letter_clicked(b))
            alpha_layout.addWidget(btn)
            self.alpha_buttons[bucket] = btn
        self.alpha_buttons["TODOS"].setChecked(True)
        self.alpha_bar.setVisible(self.cfg.show_alphabet_bar)
        root_layout.addWidget(self.alpha_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal, root)
        splitter.setChildrenCollapsible(False)

        left_panel = QWidget(splitter)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.search_input = QLineEdit(left_panel)
        self.search_input.setPlaceholderText("Filtrar título...")
        self.search_input.textChanged.connect(self._reload_table)
        left_layout.addWidget(self.search_input)

        self.tree = QTreeWidget(left_panel)
        self.tree.setHeaderLabels(["Favoritos", "Qtd"])
        self.tree.setColumnWidth(0, 220)
        self.tree.itemClicked.connect(self._on_tree_clicked)
        left_layout.addWidget(self.tree)

        center_panel = QWidget(splitter)
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)

        self.count_label = QLabel("0 filmes", center_panel)
        center_layout.addWidget(self.count_label)

        self.table = QTableWidget(0, 5, center_panel)
        self.table.setHorizontalHeaderLabels(["Índice", "Título", "Ano", "Género", "Localização"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._open_context_menu)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        self.table.horizontalHeader().setStretchLastSection(True)
        center_layout.addWidget(self.table)

        right_panel = QWidget(splitter)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(4, 0, 4, 0)

        self.cover_label = QLabel("Sem capa", right_panel)
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover_label.setMinimumHeight(320)
        right_layout.addWidget(self.cover_label)

        self.details_view = QTextBrowser(right_panel)
        self.details_view.setOpenExternalLinks(False)
        right_layout.addWidget(self.details_view, stretch=1)

        self.trailer_btn = QPushButton("Abrir Trailer no Navegador", right_panel)
        self.trailer_btn.setEnabled(False)
        self.trailer_btn.clicked.connect(self._open_selected_trailer)
        right_layout.addWidget(self.trailer_btn)

        splitter.addWidget(left_panel)
        splitter.addWidget(center_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([280, 680, 400])

        root_layout.addWidget(splitter, stretch=1)
        self.setCentralWidget(root)

    def _rebuild_menus(self) -> None:
        callbacks = MenuCallbacks(
            new_db=self._action_new_db,
            open_db=self._action_open_db,
            save_db=self._action_save_db,
            save_db_as=self._action_save_db_as,
            exit_app=self.close,
            refresh_view=self.refresh_all,
            add_movie_shortcut=self._action_add_movie,
            open_picklists=self._action_open_picklists,
            set_favorite_tree=self._action_set_tree,
            toggle_alphabet_bar=self._action_toggle_alphabet,
            set_skin=self._action_set_skin,
            open_preferences=self._action_open_preferences,
            check_links=self._action_check_links,
            maint_relink_images=self._action_maint_relink,
            maint_renumber_index=self._action_maint_renumber,
            maint_orphan_scan=self._action_maint_orphans,
            maint_duplicates=self._action_maint_duplicates,
        )
        build_menu_bar(
            self,
            callbacks,
            current_skin=self.cfg.skin,
            current_tree=self.cfg.favorite_tree,
            alphabet_visible=self.cfg.show_alphabet_bar,
        )

    def _maintenance_service(self) -> MaintenanceService:
        assert self.repo.conn is not None
        return MaintenanceService(self.repo.conn)

    def _metadata_service(self) -> MetadataUpdaterService:
        assert self.repo.conn is not None
        return MetadataUpdaterService(self.repo.conn)

    def refresh_all(self) -> None:
        self._reload_tree()
        self._reload_table()

    def _reload_tree(self) -> None:
        self.tree.clear()
        root_item = QTreeWidgetItem(self.tree, [self.repo.db_path.name, str(self.repo.count_all())])
        root_item.setData(0, Qt.ItemDataRole.UserRole, ())

        nodes: dict[tuple[str, ...], QTreeWidgetItem] = {(): root_item}
        for path_tuple, qty in self.repo.build_tree_counts(self.cfg.favorite_tree):
            parent = root_item
            acc: list[str] = []
            for part in path_tuple:
                acc.append(part)
                key = tuple(acc)
                if key not in nodes:
                    item = QTreeWidgetItem(parent, [part, ""])
                    item.setData(0, Qt.ItemDataRole.UserRole, key)
                    nodes[key] = item
                parent = nodes[key]
            parent.setText(1, str(qty))

        self.tree.expandToDepth(1)

    def _reload_table(self) -> None:
        self.current_records = self.repo.list_filmes(
            tree_mode=self.cfg.favorite_tree,
            path_filter=self.current_path_filter,
            letter_filter=self.current_letter_filter,
            search_text=self.search_input.text(),
        )
        self.table.setRowCount(len(self.current_records))
        aliases = self.cfg.field_aliases
        headers = [
            aliases.get("index_colecao", "Índice"),
            aliases.get("titulo", "Título"),
            aliases.get("ano", "Ano"),
            aliases.get("genero", "Género"),
            aliases.get("localizacao", "Localização"),
        ]
        self.table.setHorizontalHeaderLabels(headers)

        for row_idx, rec in enumerate(self.current_records):
            idx_item = QTableWidgetItem(str(rec.index_colecao))
            idx_item.setData(Qt.ItemDataRole.UserRole, rec.id)
            if self.cfg.show_list_checkboxes:
                idx_item.setFlags(idx_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                idx_item.setCheckState(
                    Qt.CheckState.Checked if rec.visto else Qt.CheckState.Unchecked
                )

            self.table.setItem(row_idx, 0, idx_item)
            self.table.setItem(row_idx, 1, QTableWidgetItem(rec.titulo))
            self.table.setItem(row_idx, 2, QTableWidgetItem(str(rec.ano or "")))
            self.table.setItem(row_idx, 3, QTableWidgetItem(rec.genero))
            self.table.setItem(row_idx, 4, QTableWidgetItem(rec.localizacao))

        self.count_label.setText(f"{len(self.current_records)} filmes")
        self._render_details(self.current_records[0] if self.current_records else None)

    def _on_tree_clicked(self, item: QTreeWidgetItem, _col: int) -> None:
        raw = item.data(0, Qt.ItemDataRole.UserRole)
        self.current_path_filter = tuple(raw) if isinstance(raw, tuple) else ()
        self._reload_table()

    def _on_letter_clicked(self, bucket: str) -> None:
        self.current_letter_filter = bucket
        for key, btn in self.alpha_buttons.items():
            btn.setChecked(key == bucket)
        self._reload_table()

    def _on_row_selected(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self.current_records):
            self._render_details(self.current_records[row])

    def _render_details(self, rec: FilmeRecord | None) -> None:
        if rec is None:
            self.cover_label.setText("Sem capa")
            self.cover_label.setPixmap(QPixmap())
            self.details_view.setHtml("")
            self.trailer_btn.setEnabled(False)
            return

        capa = Path(rec.capa_path) if rec.capa_path else None
        if capa and capa.exists():
            pm = QPixmap(str(capa)).scaled(
                280, 380, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.cover_label.setPixmap(pm)
        else:
            self.cover_label.setPixmap(QPixmap())
            self.cover_label.setText("Sem capa")

        dur = format_duration(rec.duracao_min, self.cfg.duration_format)
        self.details_view.setHtml(
            f"<h3>{rec.titulo}</h3>"
            f"<p><b>Ano:</b> {rec.ano or '-'}<br>"
            f"<b>Formato:</b> {rec.formato}<br>"
            f"<b>Duração:</b> {dur or '-'}<br>"
            f"<b>Género:</b> {rec.genero}<br>"
            f"<b>Localização:</b> {rec.localizacao}<br>"
            f"<b>Aquisição:</b> {rec.data_aquisicao or '-'}</p>"
        )
        self.trailer_btn.setEnabled(bool(rec.trailer_url.strip()))

    def _open_selected_trailer(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self.current_records):
            url = self.current_records[row].trailer_url.strip()
            if url:
                webbrowser.open(url)

    def _open_context_menu(self, pos) -> None:
        row = self.table.rowAt(pos.y())
        if row < 0 or row >= len(self.current_records):
            return
        rec = self.current_records[row]
        menu = QMenu(self)
        act_edit = menu.addAction("Editar Filme...")
        act_del = menu.addAction("Apagar Filme")
        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen == act_edit:
            self._edit_movie(rec)
        elif chosen == act_del:
            if self.cfg.confirm_remove:
                resp = QMessageBox.question(
                    self,
                    "Confirmar remoção",
                    f"Remover '{rec.titulo}'?",
                )
                if resp != QMessageBox.StandardButton.Yes:
                    return
            self.repo.delete_filme(rec.id)
            self.refresh_all()

    def _action_add_movie(self) -> None:
        dlg = MovieEditorDialog(self.cfg, self.picklists, parent=self)
        if dlg.exec():
            vals = dlg.values()
            self.repo.insert_filme(
                str(vals["titulo"]),
                ano=vals["ano"],  # type: ignore[arg-type]
                genero=str(vals["genero"]),
                localizacao=str(vals["localizacao"]),
                formato=str(vals["formato"]),
                duracao_min=vals["duracao_min"],  # type: ignore[arg-type]
                visto=bool(vals["visto"]),
                capa_path=str(vals["capa_path"]),
                trailer_url=str(vals["trailer_url"]),
                data_aquisicao=str(vals["data_aquisicao"]),
                auto_acquisition_date=self.cfg.prefill.set_acquisition_date_on_insert,
            )
            self.refresh_all()

    def _edit_movie(self, rec: FilmeRecord) -> None:
        dlg = MovieEditorDialog(self.cfg, self.picklists, record=rec, parent=self)
        if dlg.exec():
            vals = dlg.values()
            assert self.repo.conn is not None
            self.repo.conn.execute(
                """
                UPDATE filmes
                SET titulo = ?, ano = ?, genero = ?, localizacao = ?, formato = ?,
                    duracao_min = ?, visto = ?, capa_path = ?, trailer_url = ?, data_aquisicao = ?
                WHERE id = ?
                """,
                (
                    vals["titulo"],
                    vals["ano"],
                    vals["genero"],
                    vals["localizacao"],
                    vals["formato"],
                    vals["duracao_min"],
                    1 if vals["visto"] else 0,
                    vals["capa_path"],
                    vals["trailer_url"],
                    vals["data_aquisicao"],
                    rec.id,
                ),
            )
            self.repo.conn.commit()
            if not self.cfg.follow_edited_movie:
                self.current_path_filter = ()
            self.refresh_all()

    def _action_open_picklists(self) -> None:
        dlg = PickListsDialog(self.picklists, self)
        if dlg.exec():
            self.picklists = dlg.data

    def _action_check_links(self) -> None:
        results = self._metadata_service().check_trailer_links()
        if not results:
            QMessageBox.information(self, "Links", "Nenhum filme possui URL de trailer cadastrada.")
            return
        broken = [r for r in results if not r.ok]
        ok_count = len(results) - len(broken)
        summary = f"Verificados: {len(results)} | OK: {ok_count} | Com falha: {len(broken)}"
        if broken:
            sample = "\n".join(f"- {r.titulo}: {r.status}" for r in broken[:20])
            QMessageBox.warning(self, "Links Quebrados", f"{summary}\n\n{sample}")
        else:
            QMessageBox.information(self, "Links Quebrados", summary)

    def _action_new_db(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(self, "Nova Base SQLite", "", "SQLite (*.db)")
        if path_str:
            self.repo.open(Path(path_str))
            self.current_path_filter = ()
            self.refresh_all()

    def _action_open_db(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(self, "Abrir Base SQLite", "", "SQLite (*.db)")
        if path_str:
            self.repo.open(Path(path_str))
            self.current_path_filter = ()
            self.refresh_all()

    def _action_save_db(self) -> None:
        backup_dir = Path(self.cfg.folders.backup_dir)
        saved = self.repo.backup(backup_dir, tag="save")
        QMessageBox.information(self, "Guardar", f"Cópia de segurança criada em:\n{saved}")

    def _action_save_db_as(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(self, "Guardar Como", "", "SQLite (*.db)")
        if path_str:
            self.repo.save_as(Path(path_str), Path(self.cfg.folders.backup_dir))
            self.refresh_all()

    def _action_set_tree(self, mode: str) -> None:
        self.cfg.favorite_tree = mode  # type: ignore[assignment]
        self.config_store.save()
        self.current_path_filter = ()
        self.refresh_all()

    def _action_toggle_alphabet(self, visible: bool) -> None:
        self.cfg.show_alphabet_bar = visible
        self.config_store.save()
        self.alpha_bar.setVisible(visible)

    def _action_set_skin(self, skin: str) -> None:
        self.cfg.skin = skin  # type: ignore[assignment]
        self.config_store.save()
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_skin(app, skin)

    def _action_open_preferences(self) -> None:
        dlg = PreferencesDialog(self.cfg, self)
        if dlg.exec():
            self.config_store.save()
            app = QApplication.instance()
            if isinstance(app, QApplication):
                apply_skin(app, self.cfg.skin)
            self.alpha_bar.setVisible(self.cfg.show_alphabet_bar)
            self._rebuild_menus()
            self.refresh_all()

    def _action_maint_relink(self) -> None:
        old_p, ok1 = QInputDialog.getText(self, "Atualizar Links", "Pasta antiga:")
        if not ok1 or not old_p.strip():
            return
        new_p, ok2 = QInputDialog.getText(self, "Atualizar Links", "Pasta nova:", text=self.cfg.folders.images_dir)
        if not ok2 or not new_p.strip():
            return
        updated, missing = self._maintenance_service().relink_images(old_p.strip(), new_p.strip())
        QMessageBox.information(self, "Manutenção", f"Atualizados: {updated} | Em falta: {missing}")
        self.refresh_all()

    def _action_maint_renumber(self) -> None:
        crit, ok = QInputDialog.getItem(
            self,
            "Renumerar Índice",
            "Critério de ordenação:",
            ["index_colecao", "titulo", "genero", "localizacao", "ano"],
            0,
            False,
        )
        if not ok:
            return
        total = self._maintenance_service().renumber_index(crit, ascending=True)
        QMessageBox.information(self, "Manutenção", f"Índice recalculado para {total} filmes.")
        self.refresh_all()

    def _action_maint_orphans(self) -> None:
        svc = self._maintenance_service()
        res = svc.scan_orphan_images(Path(self.cfg.folders.images_dir))
        mb = res.total_bytes / (1024 * 1024)
        msg = (
            f"Ficheiros analisados: {res.scanned_files}\n"
            f"Referenciados na base: {res.referenced_files}\n"
            f"Órfãs detetadas: {len(res.orphan_paths)} ({mb:.1f} MB)\n\n"
            "Mover órfãs para quarentena?"
        )
        if not res.orphan_paths:
            QMessageBox.information(self, "Órfãs", "Nenhuma imagem órfã encontrada.")
            return
        if QMessageBox.question(self, "Quarentena de Órfãs", msg) == QMessageBox.StandardButton.Yes:
            moved = svc.quarantine_orphans(res.orphan_paths, Path(self.cfg.folders.backup_dir) / "quarentena")
            QMessageBox.information(self, "Quarentena", f"{moved} ficheiros movidos para quarentena.")

    def _action_maint_duplicates(self) -> None:
        groups = self._maintenance_service().find_duplicates_by_composite_key()
        if not groups:
            QMessageBox.information(self, "Duplicatas", "Nenhuma duplicata por (título, ano) encontrada.")
            return
        dlg = DuplicatesDialog(groups, self.cfg.confirm_remove, self)
        if dlg.exec() and dlg.ids_to_delete:
            for fid in dlg.ids_to_delete:
                self.repo.delete_filme(fid)
            self.refresh_all()

    def closeEvent(self, event) -> None:
        try:
            self.repo.backup(Path(self.cfg.folders.backup_dir), tag="exit")
        except Exception:
            pass
        self.repo.close()
        super().closeEvent(event)