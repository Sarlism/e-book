from flask import Flask
from modules.models import db
from modules.auth import auth_bp
from modules.dashboard import dashboard_bp
from modules.mahasiswa import mahasiswa_bp
from modules.dosen import dosen_bp
from modules.matakuliah import matakuliah_bp
from modules.nilai import nilai_bp
# Tambahkan import untuk modul lainnya (absensi, krs, khs)

app = Flask(__name__)

# Konfigurasi
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///akademik.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "kunci-rahasia-akademik-2026"

# Inisialisasi Database
db.init_app(app)

# Registrasi Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(mahasiswa_bp, url_prefix='/mahasiswa')
app.register_blueprint(dosen_bp, url_prefix='/dosen')
app.register_blueprint(matakuliah_bp, url_prefix='/matakuliah')
app.register_blueprint(nilai_bp, url_prefix='/nilai')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5001)

app = Flask(__name__)

# Konfigurasi Database & Security
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///akademik.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "kunci-rahasia-akademik-2026"

db = SQLAlchemy(app)

# =======================
# MODELS
# =======================

class Dosen(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nidn = db.Column(db.String(20), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    mata_kuliah = db.relationship('MataKuliah', backref='dosen_pengampu', lazy=True)

class Mahasiswa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nim = db.Column(db.String(20), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    prodi = db.Column(db.String(100))
    angkatan = db.Column(db.Integer)

class MataKuliah(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    kode = db.Column(db.String(20), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    sks = db.Column(db.Integer)
    semester = db.Column(db.Integer)  # Menentukan MK ini di semester berapa
    dosen_id = db.Column(db.Integer, db.ForeignKey('dosen.id'))

class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    mahasiswa_id = db.Column(db.Integer, db.ForeignKey('mahasiswa.id'), nullable=False)
    mata_kuliah_id = db.Column(db.Integer, db.ForeignKey('mata_kuliah.id'), nullable=False)
    
    mhs = db.relationship('Mahasiswa', backref='enrollments')
    mk = db.relationship('MataKuliah', backref='enrollments')

class Nilai(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    mahasiswa_id = db.Column(db.Integer, db.ForeignKey('mahasiswa.id'), nullable=False)
    mata_kuliah_id = db.Column(db.Integer, db.ForeignKey('mata_kuliah.id'), nullable=False)
    uts = db.Column(db.Float, default=0)
    uas = db.Column(db.Float, default=0)
    tugas = db.Column(db.Float, default=0)
    nilai_akhir = db.Column(db.Float, default=0)

    mhs = db.relationship('Mahasiswa', backref='nilai_rel')
    mk = db.relationship('MataKuliah', backref='nilai_rel')

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, dosen
    dosen_id = db.Column(db.Integer, db.ForeignKey('dosen.id'), nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# =======================
# UTILITY: PDF RENDERER
# =======================

def render_pdf_from_html(html_content):
    """Mengonversi string HTML menjadi file PDF byte stream."""
    result = io.BytesIO()
    pdf = pisa.pisaDocument(io.BytesIO(html_content.encode("utf-8")), result)
    if not pdf.err:
        result.seek(0)
        return result
    return None

# =======================
# MIDDLEWARE
# =======================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# =======================
# ROUTES: AUTH & DASHBOARD
# =======================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            session.update({
                'user_id': user.id, 
                'role': user.role, 
                'dosen_id': user.dosen_id, 
                'username': user.username
            })
            return redirect(url_for('index'))
        flash("Login Gagal!", "danger")
    return render_template('auth/login.html')

@app.route('/')
@login_required
def index():
    return render_template('dosen/dashboard.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# =======================
# ROUTES: NILAI
# =======================

@app.route('/nilai')
@login_required
def nilai_list():
    mk_id = request.args.get('mata_kuliah_id')
    daftar_peserta = []
    if mk_id:
        daftar_peserta = Enrollment.query.filter_by(mata_kuliah_id=mk_id).all()
    return render_template('nilai/nilai_list.html', daftar_peserta=daftar_peserta)

@app.route('/api/get_mk_by_semester/<int:sem>')
@login_required
def get_mk_by_semester(sem):
    d_id = session.get('dosen_id')
    if session.get('role') == 'admin':
        mks = MataKuliah.query.filter_by(semester=sem).all()
    else:
        mks = MataKuliah.query.filter_by(semester=sem, dosen_id=d_id).all()
    
    return jsonify([{'id': m.id, 'nama': f"{m.kode} - {m.nama}"} for m in mks])

@app.route('/nilai/tambah', methods=['GET', 'POST'])
@login_required
def nilai_tambah():
    if request.method == 'POST':
        flash("Data tersimpan!", "success")
        return redirect(url_for('nilai_list'))
    return render_template('nilai/nilai_form.html', mahasiswa=Mahasiswa.query.all(), matakuliah=MataKuliah.query.all())

@app.route('/nilai/upload')
@login_required
def nilai_upload():
    return render_template('nilai/nilai_upload.html')

@app.route('/nilai/prodi')
@login_required
def nilai_prodi():
    return render_template('nilai/nilai_prodi.html')

# =======================
# ROUTES: DATA MASTER
# =======================

@app.route('/mahasiswa')
@login_required
def mahasiswa_list():
    mhs = Mahasiswa.query.all()
    return render_template('mahasiswa/mahasiswa_list.html', mahasiswa=mhs)

@app.route('/dosen')
@login_required
def dosen_list():
    dsn = Dosen.query.all()
    return render_template('dosen/dosen_list.html', dosen=dsn)

@app.route('/matakuliah')
@login_required
def matakuliah_list():
    mk = MataKuliah.query.all()
    return render_template('matakuliah/matakuliah_list.html', matakuliah=mk)

# =======================
# ROUTES: FAKULTAS & PRODI
# =======================

@app.route('/fakultas/<slug>')
@login_required
def fakultas_detail(slug):
    return render_template(f'fakultas/{slug}.html')

@app.route('/prodi/<slug>')
@login_required
def prodi_detail(slug):
    return render_template(f'fakultas/prodi/{slug}.html')

# ===============================
# CRUD DOSEN (TAMBAH, EDIT, HAPUS)
# ===============================

@app.route('/dosen/tambah', methods=['GET', 'POST'])
@login_required
def dosen_tambah():
    if request.method == 'POST':
        nidn = request.form.get('nidn')
        nama = request.form.get('nama')
        
        dosen_baru = Dosen(nidn=nidn, nama=nama)
        db.session.add(dosen_baru)
        db.session.commit()
        
        flash("Data dosen berhasil ditambahkan!", "success")
        return redirect(url_for('dosen_list'))
        
    return render_template('dosen/dosen_form.html', action='tambah')

@app.route('/dosen/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def dosen_edit(id):
    dsn = Dosen.query.get_or_404(id)
    if request.method == 'POST':
        dsn.nidn = request.form.get('nidn')
        dsn.nama = request.form.get('nama')
        
        db.session.commit()
        flash("Data dosen berhasil diperbarui!", "success")
        return redirect(url_for('dosen_list'))
        
    return render_template('dosen/dosen_form.html', action='edit', dsn=dsn)

@app.route('/dosen/hapus/<int:id>')
@login_required
def dosen_hapus(id):
    dsn = Dosen.query.get_or_404(id)
    db.session.delete(dsn)
    db.session.commit()
    flash("Data dosen berhasil dihapus!", "warning")
    return redirect(url_for('dosen_list'))

# ===============================
# CRUD MAHASISWA (TAMBAH & EDIT)
# ===============================

@app.route('/mahasiswa/tambah', methods=['GET', 'POST'])
@login_required
def mahasiswa_tambah():
    if request.method == 'POST':
        nim = request.form.get('nim')
        nama = request.form.get('nama')
        prodi = request.form.get('prodi')
        angkatan = request.form.get('angkatan')
        
        mhs_baru = Mahasiswa(nim=nim, nama=nama, prodi=prodi, angkatan=angkatan)
        db.session.add(mhs_baru)
        db.session.commit()
        flash("Data berhasil ditambah!", "success")
        return redirect(url_for('mahasiswa_list'))
        
    return render_template('mahasiswa/mahasiswa_form.html', action='tambah')

@app.route('/mahasiswa/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def mahasiswa_edit(id):
    mhs = Mahasiswa.query.get_or_404(id)
    if request.method == 'POST':
        mhs.nim = request.form.get('nim')
        mhs.nama = request.form.get('nama')
        mhs.prodi = request.form.get('prodi')
        mhs.angkatan = request.form.get('angkatan')
        
        db.session.commit()
        flash("Data mahasiswa berhasil diperbarui!", "success")
        return redirect(url_for('mahasiswa_list'))
        
    return render_template('mahasiswa/mahasiswa_form.html', action='edit', mhs=mhs)

@app.route('/mahasiswa/hapus/<int:id>')
@login_required
def mahasiswa_hapus(id):
    mhs = Mahasiswa.query.get_or_404(id)
    db.session.delete(mhs)
    db.session.commit()
    flash("Data mahasiswa berhasil dihapus!", "warning")
    return redirect(url_for('mahasiswa_list'))

# =======================
# ROUTES: CETAK PDF
# =======================

@app.route('/nilai/cetak-pdf/<int:mk_id>')
@login_required
def cetak_nilai_pdf(mk_id):
    mk = MataKuliah.query.get_or_404(mk_id)
    daftar_peserta = Enrollment.query.filter_by(mata_kuliah_id=mk_id).all()
    
    # Render HTML khusus untuk PDF
    html = render_template('nilai/pdf_template.html', 
                           mk=mk, 
                           daftar_peserta=daftar_peserta,
                           tanggal_cetak="10 Januari 2026") 
    
    pdf = render_pdf_from_html(html)
    if pdf:
        return send_file(pdf, 
                         mimetype='application/pdf', 
                         download_name=f'Daftar_Nilai_{mk.kode}.pdf')
    else:
        flash("Gagal membuat PDF", "danger")
        return redirect(url_for('nilai_list'))

# =======================
# DATABASE INIT
# =======================

def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
# =====================================
# CRUD MATA KULIAH (TAMBAH, EDIT, HAPUS)
# =====================================

@app.route('/matakuliah/tambah', methods=['GET', 'POST'])
@login_required
def matakuliah_tambah():
    if request.method == 'POST':
        kode = request.form.get('kode')
        nama = request.form.get('nama')
        sks = request.form.get('sks')
        semester = request.form.get('semester')
        dosen_id = request.form.get('dosen_id')

        mk_baru = MataKuliah(
            kode=kode, 
            nama=nama, 
            sks=sks, 
            semester=semester, 
            dosen_id=dosen_id
        )
        db.session.add(mk_baru)
        db.session.commit()
        
        flash("Mata Kuliah berhasil ditambahkan!", "success")
        return redirect(url_for('matakuliah_list'))
        
    dosen = Dosen.query.all()
    return render_template('matakuliah/matakuliah_form.html', action='tambah', dosen=dosen)

@app.route('/matakuliah/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def matakuliah_edit(id):
    mk = MataKuliah.query.get_or_404(id)
    if request.method == 'POST':
        mk.kode = request.form.get('kode')
        mk.nama = request.form.get('nama')
        mk.sks = request.form.get('sks')
        mk.semester = request.form.get('semester')
        mk.dosen_id = request.form.get('dosen_id')
        
        db.session.commit()
        flash("Mata Kuliah berhasil diperbarui!", "success")
        return redirect(url_for('matakuliah_list'))
        
    dosen = Dosen.query.all()
    return render_template('matakuliah/matakuliah_form.html', action='edit', mk=mk, dosen=dosen)

@app.route('/matakuliah/hapus/<int:id>')
@login_required
def matakuliah_hapus(id):
    mk = MataKuliah.query.get_or_404(id)
    db.session.delete(mk)
    db.session.commit()
    flash("Mata Kuliah berhasil dihapus!", "warning")
    return redirect(url_for('matakuliah_list'))
if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5001) # Ganti ke 5001