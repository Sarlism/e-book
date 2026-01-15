import os

# Struktur folder & file SIAKAD
structure = {
    "modules": [
        "__init__.py",
        "models.py",
        "auth.py",
        "mahasiswa.py",
        "dosen.py",
        "matakuliah.py",
        "nilai.py",
        "krs.py",
        "khs.py",
        "absensi.py",
        "dashboard.py"
    ],
    "templates": {
        "layouts": ["base.html"],
        "auth": ["login.html", "register.html"],
        "dashboard": ["index.html"],
        "mahasiswa": ["mahasiswa_list.html", "mahasiswa_form.html"],
        "dosen": ["dosen_list.html", "dosen_form.html"],
        "matakuliah": ["matakuliah_list.html", "matakuliah_form.html"],
        "nilai": ["nilai_list.html", "nilai_form.html", "nilai_kelas.html", "nilai_prodi.html"],
        "krs": ["krs_list.html", "krs_form.html"],
        "khs": ["khs_list.html"],
        "absensi": ["absensi_list.html"]
    },
    "static": {
        "css": ["style.css"],
        "js": ["script.js"],
        "img": [],
        "uploads": []
    },
    "instance": ["database.db"]
}

def create_structure(base_path="."):
    for folder, content in structure.items():
        folder_path = os.path.join(base_path, folder)

        if isinstance(content, list):
            # create folder
            os.makedirs(folder_path, exist_ok=True)
            # create files
            for file in content:
                open(os.path.join(folder_path, file), 'a').close()

        elif isinstance(content, dict):
            # nested folders
            for subfolder, files in content.items():
                sub_path = os.path.join(folder_path, subfolder)
                os.makedirs(sub_path, exist_ok=True)
                for file in files:
                    open(os.path.join(sub_path, file), 'a').close()

    print("📁 Struktur folder & file SIAKAD berhasil dibuat!")

if __name__ == "__main__":
    create_structure()
