from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.config_store import AppConfig
from app.media_service import import_cover_to_library
from app.repo import FilmeRecord
from app.text_formatters import capitalize_preserve_roman


class MovieEditorDialog(QDialog):
    def __init__(
        self,
        config: AppConfig,
        picklists: dict[str, list[str]],
        record: FilmeRecord | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.record = record
        self.setWindowTitle("Editar Filme" if record else "Novo Filme")
        self.resize(520, 380)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.ed_titulo = QLineEdit(record.titulo if record else "", self)
        form.addRow("Título:", self.ed_titulo)

        self.spin_ano = QSpinBox(self)
        self.spin_ano.setRange(0, 2100)
        self.spin_ano.setSpecialValueText("-")
        self.spin_ano.setValue(record.ano if (record and record.ano) else 0)
        form.addRow("Ano:", self.spin_ano)

        self.cmb_genero = self._make_combo(picklists.get("genero", ["Ação", "Drama", "Suspense", "Terror", "Ficção"]))
        self.cmb_genero.setCurrentText(record.genero if record else "Suspense")
        form.addRow("Género:", self.cmb_genero)

        self.cmb_localizacao = self._make_combo(picklists.get("localizacao", ["Novo", "01 - Drama", "05 - Terror", "09 - Ficção"]))
        self.cmb_localizacao.setCurrentText(record.localizacao if record else config.prefill.localizacao)
        form.addRow("Localização:", self.cmb_localizacao)

        self.cmb_formato = self._make_combo(picklists.get("formato", ["MKV", "MP4", "Blu-ray", "DVD"]))
        self.cmb_formato.setCurrentText(record.formato if record else config.prefill.formato)
        form.addRow("Formato:", self.cmb_formato)

        self.spin_duracao = QSpinBox(self)
        self.spin_duracao.setRange(0, 999)
        self.spin_duracao.setSpecialValueText("-")
        self.spin_duracao.setValue(record.duracao_min if (record and record.duracao_min) else 0)
        form.addRow("Duração (min):", self.spin_duracao)

        capa_box = QWidget(self)
        capa_hl = QHBoxLayout(capa_box)
        capa_hl.setContentsMargins(0, 0, 0, 0)
        self.ed_capa = QLineEdit(record.capa_path if record else "", capa_box)
        btn_capa = QPushButton("Importar Capa...", capa_box)
        btn_capa.clicked.connect(self._import_cover)
        capa_hl.addWidget(self.ed_capa)
        capa_hl.addWidget(btn_capa)
        form.addRow("Capa:", capa_box)

        self.ed_trailer = QLineEdit(record.trailer_url if record else "", self)
        form.addRow("URL do Trailer:", self.ed_trailer)

        self.ed_aquisicao = QLineEdit(
            record.data_aquisicao
            if record
            else (datetime.now().strftime("%Y-%m-%d") if config.prefill.set_acquisition_date_on_insert else ""),
            self,
        )
        form.addRow("Aquisição:", self.ed_aquisicao)

        self.chk_visto = QCheckBox("Visto", self)
        self.chk_visto.setChecked(record.visto if record else config.prefill.visto)
        form.addRow("", self.chk_visto)

        layout.addLayout(form)

        btns = QHBoxLayout()
        btns.addStretch()
        btn_ok = QPushButton("Guardar", self)
        btn_cancel = QPushButton("Cancelar", self)
        btn_ok.clicked.connect(self._validate_and_accept)
        btn_cancel.clicked.connect(self._cancel_with_confirm)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

    def _make_combo(self, items: list[str]) -> QComboBox:
        cmb = QComboBox(self)
        cmb.setEditable(True)
        cmb.addItems(items)
        return cmb

    def _import_cover(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Capa",
            "",
            "Imagens (*.jpg *.jpeg *.png *.webp *.bmp)",
        )
        if not path_str:
            return
        try:
            dest = import_cover_to_library(Path(path_str), Path(self.config.folders.images_dir))
            self.ed_capa.setText(str(dest))
        except Exception as exc:
            QMessageBox.warning(self, "Erro ao copiar capa", str(exc))

    def _validate_and_accept(self) -> None:
        if not self.ed_titulo.text().strip():
            QMessageBox.warning(self, "Campo obrigatório", "Informe o título do filme.")
            return
        self.accept()

    def _cancel_with_confirm(self) -> None:
        if self.config.confirm_cancel_edit:
            resp = QMessageBox.question(self, "Cancelar", "Descartar as alterações?")
            if resp != QMessageBox.StandardButton.Yes:
                return
        self.reject()

    def values(self) -> dict[str, object]:
        ano_val = self.spin_ano.value()
        dur_val = self.spin_duracao.value()
        return {
            "titulo": capitalize_preserve_roman(self.ed_titulo.text().strip()),
            "ano": ano_val if ano_val > 0 else None,
            "genero": self.cmb_genero.currentText().strip() or "Sem Género",
            "localizacao": self.cmb_localizacao.currentText().strip() or "Novo",
            "formato": self.cmb_formato.currentText().strip() or "MKV",
            "duracao_min": dur_val if dur_val > 0 else None,
            "capa_path": self.ed_capa.text().strip(),
            "trailer_url": self.ed_trailer.text().strip(),
            "data_aquisicao": self.ed_aquisicao.text().strip(),
            "visto": self.chk_visto.isChecked(),
        }