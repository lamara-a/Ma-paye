# -*- coding: utf-8 -*-
"""Gestion de travail et solde (KivyMD + SQLite)."""
import sqlite3
import sys
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.screenmanager import Screen, ScreenManager
from kivymd.app import MDApp
from kivymd.uix.button import MDRoundFlatIconButton
from kivymd.uix.datatables import MDDataTable
from kivymd.uix.dialog import MDDialog

DB_NAME = "gest_compte.db"
DEFAULT_CODES = ["1975", "1004", "0410", "1075", "0475", "7575"]


def get_conn():
    return sqlite3.connect(DB_NAME)


def ensure_schema():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS compte (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Mois TEXT,
            Jdtravaille TEXT,
            Jdrecuperation TEXT,
            Solde REAL,
            Datedepayement TEXT,
            Date_de_departs TEXT,
            Date_de_retour TEXT
        )"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS motcle (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Clef TEXT UNIQUE
        )"""
    )
    conn.commit()
    conn.close()


class Login(Screen):
    def quitter(self):
        MDApp.get_running_app().stop()
        sys.exit(0)

    def entrer(self):
        ensure_schema()
        code = self.valide.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT Clef FROM motcle WHERE Clef = ?", (code,))
        db_match = cur.fetchone()
        conn.close()

        if code in DEFAULT_CODES or db_match is not None:
            self.valide.text = ""
            self.manager.current = "acceuil"
        else:
            self.valide.text = ""
            self.valide.helper_text = "Code invalide (4 chiffres requis)"


class RegisterPage(Screen):
    def creer_code(self):
        ensure_schema()
        code = self.nouveau_code.text.strip()
        if len(code) != 4 or not code.isdigit():
            self.status_lbl.text = "Entrez exactement 4 chiffres."
            return
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO motcle (Clef) VALUES (?)", (code,))
            conn.commit()
            self.nouveau_code.text = ""
            self.status_lbl.text = "Code enregistré avec succès."
            self.manager.current = "connect"
        except sqlite3.IntegrityError:
            self.status_lbl.text = "Ce code existe déjà."
        finally:
            conn.close()

    def retour(self):
        self.manager.current = "connect"


class AcceuilPage(Screen):
    def login(self):
        self.manager.current = "login"

    def exite(self):
        self.manager.current = "connect"


class GestionPage(Screen):
    def date_retour(self):
        self.manager.current = "retour"

    def create_tb(self):
        self.manager.current = "create"

    def ajouter(self):
        self.manager.current = "ajouter"

    def mise_jour(self):
        self.manager.current = "mise_jr"

    def recherche(self):
        self.manager.current = "recherche"

    def supprimer(self):
        self.manager.current = "delete"

    def gestion_col(self):
        self.manager.current = "colonne"

    def banque(self):
        self.manager.current = "banque"

    def afficher(self):
        self.manager.current = "afficheur"

    def sortir(self):
        self.manager.current = "acceuil"


class ColonnesPage(Screen):
    def ajouter_colonne(self):
        colonne = self.ajoute_col.text.strip().replace(" ", "_")
        if not colonne or not colonne.replace("_", "").isalnum():
            return
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(f"ALTER TABLE compte ADD COLUMN {colonne} TEXT DEFAULT ''")
        conn.commit()
        conn.close()
        self.ajoute_col.text = ""
        self.manager.current = "succes"

    def renomer_colonne(self):
        noom_tb = self.nom_table.text.strip() or "compte"
        ancien = self.ancien_col.text.strip()
        nouveau = self.nouveau_col.text.strip().replace(" ", "_")
        if not ancien or not nouveau:
            return
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute(f"ALTER TABLE {noom_tb} RENAME COLUMN {ancien} TO {nouveau}")
            conn.commit()
            self.manager.current = "succes"
        finally:
            conn.close()

    def supprimer_col(self):
        col = self.ancien_col.text.strip()
        if not col or col in ("id", "Mois", "Solde"):
            return
        conn = get_conn()
        cur = conn.cursor()
        try:
            cur.execute(f"ALTER TABLE compte DROP COLUMN {col}")
            conn.commit()
            self.manager.current = "succes"
        finally:
            conn.close()

    def quitter(self):
        self.manager.current = "login"


class SuccesPage(Screen):
    def quitter(self):
        self.manager.current = "login"


class DateretourPage(Screen):
    def date_reprise(self):
        mois = self.mois_rep.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT Date_de_departs FROM compte WHERE Mois = ?", (mois,))
        row = cur.fetchone()
        conn.close()
        self.date_rep.text = str(row[0] or "") if row else "Non trouvé"

    def date_retour(self):
        mois = self.mois_rep.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT Date_de_retour FROM compte WHERE Mois = ?", (mois,))
        row = cur.fetchone()
        conn.close()
        self.date_ret.text = str(row[0] or "") if row else "Non trouvé"

    def quitter(self):
        self.suprimer()
        self.manager.current = "login"

    def suprimer(self):
        self.mois_rep.text = ""
        self.date_rep.text = ""
        self.date_ret.text = ""


class CreatedbPage(Screen):
    def creer_bd(self):
        ensure_schema()
        self.manager.current = "succes"

    def quitter(self):
        self.manager.current = "login"


class AjouterPage(Screen):
    def ajouter_db(self):
        ensure_schema()
        mois = self.mois_dtt.text.strip()
        jour_t = self.jour_dtt.text.strip()
        jour_r = self.jour_drr.text.strip()
        try:
            solde = float(self.solde_.text.strip() or 0)
        except ValueError:
            solde = 0.0
        date_p = self.date_dpp.text.strip()

        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO compte
               (Mois, Jdtravaille, Jdrecuperation, Solde, Datedepayement, Date_de_departs, Date_de_retour)
               VALUES (?, ?, ?, ?, ?, '', '')""",
            (mois, jour_t, jour_r, solde, date_p),
        )
        conn.commit()
        conn.close()
        self.lba_t.font_size = 24
        self.lba_t.text = f"Votre mois de {mois} est ajouté"

    def annuler(self):
        self.suprimer()

    def quitter(self):
        self.suprimer()
        self.manager.current = "login"

    def suprimer(self):
        self.mois_dtt.text = ""
        self.jour_dtt.text = ""
        self.jour_drr.text = ""
        self.solde_.text = ""
        self.date_dpp.text = ""


class Mise_ajourPage(Screen):
    def miseajour(self):
        mois_rech = self.recher.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            """UPDATE compte
               SET Mois=?, Jdtravaille=?, Jdrecuperation=?, Solde=?,
                   Datedepayement=?, Date_de_departs=?, Date_de_retour=?
               WHERE Mois=?""",
            (
                self.mois_dtt.text.strip(),
                self.jour_dtt.text.strip(),
                self.jour_drr.text.strip(),
                float(self.solde_.text.strip() or 0),
                self.date_dpp.text.strip(),
                self.date_rp.text.strip(),
                self.date_rt.text.strip(),
                mois_rech,
            ),
        )
        conn.commit()
        conn.close()
        self.manager.current = "succes"

    def recherche(self):
        mois = self.recher.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM compte WHERE Mois = ?", (mois,))
        row = cur.fetchone()
        conn.close()
        if row:
            self.mois_dtt.text = str(row[1] or "")
            self.jour_dtt.text = str(row[2] or "")
            self.jour_drr.text = str(row[3] or "")
            self.solde_.text = str(row[4] or "")
            self.date_dpp.text = str(row[5] or "")
            self.date_rp.text = str(row[6] or "")
            self.date_rt.text = str(row[7] or "")

    def quitter(self):
        self.suprimer()
        self.manager.current = "login"

    def suprimer(self):
        self.recher.text = ""
        self.mois_dtt.text = ""
        self.jour_dtt.text = ""
        self.jour_drr.text = ""
        self.solde_.text = ""
        self.date_dpp.text = ""
        self.date_rp.text = ""
        self.date_rt.text = ""


class RecherchePage(Screen):
    def _remplir(self, row):
        self.mois_dtt.text = str(row[1] or "")
        self.jour_dtt.text = str(row[2] or "")
        self.jour_drr.text = str(row[3] or "")
        self.solde_.text = str(row[4] or "")
        self.date_dpp.text = str(row[5] or "")

    def recherche_id(self):
        val = self.reche_m.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM compte WHERE id = ?", (val,))
        row = cur.fetchone()
        conn.close()
        if row:
            self._remplir(row)
            self.lba_t.text = f"Solde ID {val} : {row[1]}"

    def recherche_mois(self):
        mois = self.reche_m.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM compte WHERE Mois = ?", (mois,))
        row = cur.fetchone()
        conn.close()
        if row:
            self._remplir(row)
            self.lba_t.text = f"Votre solde du mois de {mois}"

    def quitter(self):
        self.suprimer()
        self.manager.current = "login"

    def suprimer(self):
        self.lba_t.text = "Recherche par mois"
        self.reche_m.text = ""
        self.mois_dtt.text = ""
        self.jour_dtt.text = ""
        self.jour_drr.text = ""
        self.solde_.text = ""
        self.date_dpp.text = ""


class ResultatPage(Screen):
    def quitter(self):
        self.manager.current = "login"


class SupprimerPage(Screen):
    def supprimer_mois(self):
        cible = self.sup_champ.text.strip()
        if not cible:
            return
        conn = get_conn()
        cur = conn.cursor()
        if cible.isdigit():
            cur.execute("DELETE FROM compte WHERE id = ?", (int(cible),))
        else:
            cur.execute("DELETE FROM compte WHERE Mois = ?", (cible,))
        conn.commit()
        conn.close()
        self.sup_champ.text = ""
        self.manager.current = "succes"

    def quitter(self):
        self.manager.current = "login"


class BanquePage(Screen):
    def affiche_ts(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT Mois, Solde FROM compte")
        rows = cur.fetchall()
        conn.close()
        total = sum(float(r[1] or 0) for r in rows)
        lignes = [f"{r[0]} : {r[1]} DA" for r in rows]
        lignes.append(f"Total : {total:.2f} DA")
        self.affiche_m.text = "\n".join(lignes)

    def affiche_pm(self):
        mois = self.affiche_s.text.strip()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT Mois, Solde FROM compte WHERE Mois = ?", (mois,))
        rows = cur.fetchall()
        conn.close()
        self.affiche_m.text = "\n".join(f"{r[0]} : {r[1]} DA" for r in rows) or "Aucun résultat"

    def quitter(self):
        self.supprimer()
        self.manager.current = "login"

    def supprimer(self):
        self.affiche_s.text = ""
        self.affiche_m.text = ""


class AfficheurPage(Screen):
    def on_pre_enter(self, *args):
        self.afficher()

    def afficher(self):
        self.aff_t.clear_widgets()
        table = MDDataTable(
            size_hint=(0.95, 0.72),
            pos_hint={"center_x": 0.5, "center_y": 0.58},
            use_pagination=True,
            rows_num=6,
            column_data=[
                ("ID", dp(16)),
                ("Mois", dp(30)),
                ("J. Travail", dp(24)),
                ("J. Récup", dp(24)),
                ("Solde (DA)", dp(28)),
                ("Date paye", dp(32)),
                ("Départ", dp(28)),
                ("Retour", dp(28)),
            ],
            row_data=self.load_data(),
        )
        bt = MDRoundFlatIconButton(
            text="Quitter la page",
            md_bg_color="red",
            text_color="white",
            size_hint=(0.80, 0.06),
            pos_hint={"center_x": 0.5, "y": 0.08},
            on_release=lambda x: self.quitter(),
        )
        self.aff_t.add_widget(table)
        self.aff_t.add_widget(bt)

    def load_data(self):
        ensure_schema()
        conn = get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, Mois, Jdtravaille, Jdrecuperation, Solde, Datedepayement, Date_de_departs, Date_de_retour FROM compte"
        )
        data = cursor.fetchall()
        conn.close()
        return data

    def quitter(self):
        self.manager.current = "login"


class WindowManager(ScreenManager):
    pass


class MyApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "Indigo"
        ensure_schema()
        return Builder.load_file("mise_jr_db.kv")


if __name__ == "__main__":
    MyApp().run()
