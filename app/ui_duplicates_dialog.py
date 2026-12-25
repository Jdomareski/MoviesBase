from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.services.maintenance_service import DuplicateGroup


class DuplicatesDialog(QDialog):
    def __init__(self, groups: list[DuplicateGroup], confirm_remove: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.groups = list(groups)
        self.confirm_remove = confirm_remove
        self.ids_to_delete: list[int] = []

        self.setWindowTitle(f"Duplicatas por Chave Composta ({len(self.groups)} grupos)")
        self.resize(920, 520)

        root = QVBoxLayout(self)
        body = QHBoxLayout()

        # Coluna esquerda: grupos
        self.group_list = QListWidget(self)
        self.group_list.setMinimumWidth(280)
        for g in self.groups:
            titulo, ano = g.key
            self.group_list.addItem(f"{titulo or '(sem título)'} ({ano or '-'}) — {len(g.items)}")
        self.group_list.currentRowChanged.connect(self._on_group_changed)
        body.addWidget(self.group_list)

        # Coluna direita: comparação lado a lado
        right = QVBoxLayout()
        self.cards_layout = QHBoxLayout()
        self.cards_container = QWidget(self)
        self.cards_container.setLayout(self.cards_layout)
        right.addWidget(self.cards_container, stretch=1)

        actions = QHBoxLayout()
        self.btn_keep_first = QPushButton("Marcar extras para remoção (manter 1.º)", self)
        self.btn_keep_first.clicked.connect(self._mark_extras_for_removal)
        actions.addWidget(self.btn_keep_first)
        right.addLayout(actions)

        body.addLayout(right, stretch=1)
        root.addLayout(body, stretch=1)

        footer = QHBoxLayout()
        self.status_lbl = QLabel("0 registos marcados para remoção", self)
        footer.addWidget(self.status_lbl)
        footer.addStretch()

        btn_apply = QPushButton("Aplicar Remoções", self)
        btn_close = QPushButton("Fechar", self)
        btn_apply.clicked.connect(self._apply_and_accept)
        btn_close.clicked.connect(self.reject)
        footer.addWidget(btn_apply)
        footer.addWidget(btn_close)
        root.addLayout(footer)

        if self.groups:
            self.group_list.setCurrentRow(0)

    def _clear_cards(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _on_group_changed(self, row: int) -> None:
        self._clear_cards()
        if row < 0 or row >= len(self.groups):
            return

        grp = self.groups[row]
        for filme_id, idx_col, titulo, ano, capa_path in grp.items:
            card = QWidget(self.cards_container)
            lay = QVBoxLayout(card)

            img = QLabel("Sem capa", card)
            img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            img.setFixedSize(220, 300)
            p = Path(capa_path) if capa_path else None
            if p and p.exists():
                pm = QPixmap(str(p)).scaled(
                    220, 300, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                img.setPixmap(pm)
            lay.addWidget(img)

            marked = " [REMOVER]" if filme_id in self.ids_to_delete else ""
            info = QLabel(f"ID {filme_id} | Ínc. {idx_col}\n{titulo} ({ano or '-'})\n{marked}", card)
            info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(info)

            btn_toggle = QPushButton(
                "Desmarcar" if filme_id in self.ids_to_delete else "Marcar p/ Remover",
                card,
            )
            btn_toggle.clicked.connect(lambda _c=False, fid=filme_id: self._toggle_id(fid))
            lay.addWidget(btn_toggle)

            self.cards_layout.addWidget(card)

    def _toggle_id(self, filme_id: int) -> None:
        if filme_id in self.ids_to_delete:
            self.ids_to_delete.remove(filme_id)
        else:
            self.ids_to_delete.append(filme_id)
        self._update_status()
        self._on_group_changed(self.group_list.currentRow())

    def _mark_extras_for_removal(self) -> None:
        row = self.group_list.currentRow()
        if row < 0 or row >= len(self.groups):
            return
        grp = self.groups[row]
        for filme_id, *_ in grp.items[1:]:
            if filme_id not in self.ids_to_delete:
                self.ids_to_delete.append(filme_id)
        self._update_status()
        self._on_group_changed(row)

    def _update_status(self) -> None:
        self.status_lbl.setText(f"{len(self.ids_to_delete)} registos marcados para remoção")

    def _apply_and_accept(self) -> None:
        if not self.ids_to_delete:
            self.reject()
            return
        if self.confirm_remove:
            resp = QMessageBox.question(
                self,
                "Confirmar remoção em lote",
                f"Remover {len(self.ids_to_delete)} registo(s) duplicado(s)?",
            )
            if resp != QMessageBox.StandardButton.Yes:
                return
        self.accept()