from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class PickListsDialog(QDialog):
    def __init__(self, lists_data: dict[str, list[str]], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.data = {k: list(v) for k, v in lists_data.items()}
        self.setWindowTitle("Gerir Listas")
        self.resize(420, 380)

        lay = QVBoxLayout(self)
        self.combo = QComboBox(self)
        self.combo.addItems(list(self.data.keys()))
        self.combo.currentTextChanged.connect(self._reload_list)
        lay.addWidget(self.combo)

        self.list_widget = QListWidget(self)
        lay.addWidget(self.list_widget)

        ops = QHBoxLayout()
        btn_add = QPushButton("Adicionar", self)
        btn_rem = QPushButton("Remover", self)
        btn_add.clicked.connect(self._add_item)
        btn_rem.clicked.connect(self._remove_item)
        ops.addWidget(btn_add)
        ops.addWidget(btn_rem)
        lay.addLayout(ops)

        bottom = QHBoxLayout()
        bottom.addStretch()
        btn_ok = QPushButton("Guardar", self)
        btn_cancel = QPushButton("Cancelar", self)
        btn_ok.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)
        bottom.addWidget(btn_ok)
        bottom.addWidget(btn_cancel)
        lay.addLayout(bottom)

        self._reload_list(self.combo.currentText())

    def _reload_list(self, category: str) -> None:
        self.list_widget.clear()
        if category in self.data:
            self.list_widget.addItems(self.data[category])

    def _add_item(self) -> None:
        cat = self.combo.currentText()
        if not cat:
            return
        text, ok = QInputDialog.getText(self, "Novo item", f"Adicionar a {cat}:")
        value = text.strip()
        if ok and value and value not in self.data[cat]:
            self.data[cat].append(value)
            self._reload_list(cat)

    def _remove_item(self) -> None:
        cat = self.combo.currentText()
        row = self.list_widget.currentRow()
        if cat and row >= 0:
            self.data[cat].pop(row)
            self._reload_list(cat)