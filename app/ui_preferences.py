from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config_store import AppConfig


class PreferencesDialog(QDialog):
    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Preferências")
        self.resize(720, 480)

        layout = QVBoxLayout(self)
        tabs = QTabWidget(self)
        tabs.addTab(self._build_behavior_tab(), "Comportamento")
        tabs.addTab(self._build_customization_tab(), "Personalização")
        tabs.addTab(self._build_folders_tab(), "Pastas")
        layout.addWidget(tabs)

        btns = QHBoxLayout()
        btns.addStretch()
        btn_ok = QPushButton("Guardar", self)
        btn_cancel = QPushButton("Cancelar", self)
        btn_ok.clicked.connect(self._save_and_accept)
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

    def _build_behavior_tab(self) -> QWidget:
        w = QWidget(self)
        lay = QVBoxLayout(w)

        grp_conf = QGroupBox("Confirmar ações", w)
        g1 = QVBoxLayout(grp_conf)
        self.chk_confirm_remove = QCheckBox("Ao remover itens", grp_conf)
        self.chk_confirm_remove.setChecked(self.config.confirm_remove)
        self.chk_confirm_cancel = QCheckBox("Ao cancelar edição", grp_conf)
        self.chk_confirm_cancel.setChecked(self.config.confirm_cancel_edit)
        g1.addWidget(self.chk_confirm_remove)
        g1.addWidget(self.chk_confirm_cancel)
        lay.addWidget(grp_conf)

        grp_edit = QGroupBox("Após editar um filme", w)
        g2 = QVBoxLayout(grp_edit)
        self.rb_follow = QRadioButton("Seguir o filme editado", grp_edit)
        self.rb_keep_folder = QRadioButton("Manter a pasta atual selecionada", grp_edit)
        self.rb_follow.setChecked(self.config.follow_edited_movie)
        self.rb_keep_folder.setChecked(not self.config.follow_edited_movie)
        g2.addWidget(self.rb_follow)
        g2.addWidget(self.rb_keep_folder)
        lay.addWidget(grp_edit)

        note = QLabel(
            "Regras fixas no código: capas são copiadas para a pasta de imagens e "
            "trailers abrem sempre no navegador.",
            w,
        )
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch()
        return w

    def _build_customization_tab(self) -> QWidget:
        w = QWidget(self)
        lay = QVBoxLayout(w)

        grp_dur = QGroupBox("Duração do filme", w)
        g1 = QVBoxLayout(grp_dur)
        self.rb_dur_hm = QRadioButton("Horas e minutos (ex.: 2h 05min)", grp_dur)
        self.rb_dur_min = QRadioButton("Minutos (ex.: 125 min)", grp_dur)
        self.rb_dur_hm.setChecked(self.config.duration_format == "hours_minutes")
        self.rb_dur_min.setChecked(self.config.duration_format == "minutes")
        g1.addWidget(self.rb_dur_hm)
        g1.addWidget(self.rb_dur_min)
        lay.addWidget(grp_dur)

        self.chk_checkboxes = QCheckBox("Mostrar caixas de seleção na lista", w)
        self.chk_checkboxes.setChecked(self.config.show_list_checkboxes)
        lay.addWidget(self.chk_checkboxes)

        lay.addWidget(QLabel("Tipo de letra fixo: Segoe UI", w))
        lay.addStretch()
        return w

    def _build_folders_tab(self) -> QWidget:
        w = QWidget(self)
        form = QFormLayout(w)
        f = self.config.folders

        self.ed_images = self._folder_row(form, "Imagens:", f.images_dir)
        self.ed_thumbs = self._folder_row(form, "Miniaturas:", f.thumbnails_dir)
        self.ed_list_imgs = self._folder_row(form, "Imagens da lista:", f.list_item_images_dir)
        self.ed_backup = self._folder_row(form, "Cópia de segurança:", f.backup_dir)
        self.ed_templates = self._folder_row(form, "Modelos:", f.templates_dir)
        self.ed_settings = self._folder_row(form, "Configurações:", f.settings_dir)

        self.chk_verify_paths = QCheckBox(
            "Verificar automaticamente o caminho das imagens ao abrir", w
        )
        self.chk_verify_paths.setChecked(f.verify_image_paths_on_load)
        form.addRow("", self.chk_verify_paths)
        return w

    def _folder_row(self, form: QFormLayout, label: str, initial: str) -> QLineEdit:
        box = QWidget(self)
        hl = QHBoxLayout(box)
        hl.setContentsMargins(0, 0, 0, 0)
        edit = QLineEdit(initial, box)
        btn = QPushButton("Escolher...", box)
        btn.clicked.connect(lambda _c=False, e=edit: self._pick_dir(e))
        hl.addWidget(edit)
        hl.addWidget(btn)
        form.addRow(label, box)
        return edit

    def _pick_dir(self, target: QLineEdit) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Selecionar pasta", target.text())
        if chosen:
            target.setText(chosen)

    def _save_and_accept(self) -> None:
        self.config.confirm_remove = self.chk_confirm_remove.isChecked()
        self.config.confirm_cancel_edit = self.chk_confirm_cancel.isChecked()
        self.config.follow_edited_movie = self.rb_follow.isChecked()
        self.config.duration_format = "minutes" if self.rb_dur_min.isChecked() else "hours_minutes"
        self.config.show_list_checkboxes = self.chk_checkboxes.isChecked()

        f = self.config.folders
        f.images_dir = self.ed_images.text().strip()
        f.thumbnails_dir = self.ed_thumbs.text().strip()
        f.list_item_images_dir = self.ed_list_imgs.text().strip()
        f.backup_dir = self.ed_backup.text().strip()
        f.templates_dir = self.ed_templates.text().strip()
        f.settings_dir = self.ed_settings.text().strip()
        f.verify_image_paths_on_load = self.chk_verify_paths.isChecked()
        self.accept()