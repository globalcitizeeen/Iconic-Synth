# Sube la carpeta del proyecto al repo privado de GitHub, sin git.
# Usa la herramienta gh (ya conectada a la cuenta) y la API de GitHub:
# sube solo los archivos que cambiaron, borra del repo los que ya no están
# en la carpeta y deja todo en un commit nuevo en la rama develop.
# main es producción: los cambios pasan de develop a main con un pull request.
# Para subir a otra rama: RAMA=otra ruby github/subir.rb "Qué cambió"
#
# Se corre desde la carpeta del proyecto:
#   ruby github/subir.rb "Qué cambió"
#
# Respeta .gitignore (patrones simples: nombre de archivo o ruta).

require 'json'
require 'open3'
require 'digest'
require 'tempfile'

REPO   = 'globalcitizeeen/Iconic-Synths'
GH     = [File.expand_path('~/.local/bin/gh'), 'gh'].find { |g| g == 'gh' || File.executable?(g) }

Dir.chdir(File.expand_path('..', __dir__))
mensaje = ARGV[0].to_s.dup.force_encoding('UTF-8').strip
mensaje = "Actualización #{Time.now.strftime('%Y-%m-%d %H:%M')}" if mensaje.empty?
mensaje += "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"

def api(path, method: 'GET', body: nil, permitir_error: false)
  args = [GH, 'api', '-X', method, '-H', 'Accept: application/vnd.github+json', path]
  file = nil
  if body
    file = Tempfile.new('gh-body')
    file.binmode
    file.write(JSON.generate(body))
    file.close
    args += ['--input', file.path]
  end
  out, err, st = Open3.capture3(*args)
  file&.unlink
  unless st.success?
    return nil if permitir_error
    abort "Falló #{method} #{path}: #{err.strip} #{out[0, 300]}"
  end
  out.strip.empty? ? {} : JSON.parse(out)
end

# Archivos locales, menos los que excluye .gitignore
ignorados = File.exist?('.gitignore') ? File.readlines('.gitignore', chomp: true).map(&:strip).reject { |l| l.empty? || l.start_with?('#') } : []
ignorado = lambda do |ruta|
  ruta.split('/').include?('.git') || ignorados.any? do |pat|
    pat.include?('/') ? File.fnmatch(pat.sub(%r{^/}, ''), ruta, File::FNM_PATHNAME | File::FNM_DOTMATCH) : File.fnmatch(pat, File.basename(ruta), File::FNM_DOTMATCH)
  end
end
locales = Dir.glob('**/*', File::FNM_DOTMATCH).select { |f| File.file?(f) && !File.symlink?(f) }.reject { |f| ignorado.(f) }.sort

blob_sha = ->(datos) { Digest::SHA1.hexdigest("blob #{datos.bytesize}\0".b + datos) }

# Estado actual del repo (si está vacío, el primer archivo va por la API de contenidos)
BRANCH = (ENV["RAMA"].to_s.strip.empty? ? "develop" : ENV["RAMA"].strip)
abort "main es producción: subí a develop y pasá los cambios con un pull request." if BRANCH == "main" && ENV["FORZAR_MAIN"] != "1"
ref = api("repos/#{REPO}/git/ref/heads/#{BRANCH}", permitir_error: true)
if ref.nil?
  primero = locales.include?('.gitignore') ? '.gitignore' : locales.first
  yo = api('user')
  anonimo = { name: yo['login'], email: "#{yo['id']}+#{yo['login']}@users.noreply.github.com" }
  r = api("repos/#{REPO}/contents/#{primero}", method: 'PUT',
          body: { message: 'Primer archivo', content: [File.binread(primero)].pack('m0'), author: anonimo, committer: anonimo })
  padre = r['commit']['sha']
else
  padre = ref['object']['sha']
end
arbol_actual = api("repos/#{REPO}/git/commits/#{padre}")['tree']['sha']
remotos = {}
api("repos/#{REPO}/git/trees/#{arbol_actual}?recursive=1")['tree'].each { |e| remotos[e['path']] = e['sha'] if e['type'] == 'blob' }

# Subir los archivos nuevos o cambiados
subidos = []
entradas = locales.map do |ruta|
  datos = File.binread(ruta)
  sha = blob_sha.(datos)
  if remotos[ruta] != sha
    r = api("repos/#{REPO}/git/blobs", method: 'POST', body: { content: [datos].pack('m0'), encoding: 'base64' })
    abort "GitHub guardó #{ruta} distinto (#{r['sha']} ≠ #{sha})" unless r['sha'] == sha
    subidos << ruta
    puts "  ↑ #{ruta} (#{(datos.bytesize / 1024.0).round} KB)"
  end
  { path: ruta, mode: File.executable?(ruta) ? '100755' : '100644', type: 'blob', sha: sha }
end
borrados = remotos.keys - locales
borrados.each { |r| puts "  ✕ #{r}" }

arbol = api("repos/#{REPO}/git/trees", method: 'POST', body: { tree: entradas })['sha']
if arbol == arbol_actual
  puts 'No hay cambios: GitHub ya tiene esta versión.'
  exit 0
end
# Autor con la dirección anónima de GitHub, para que el email personal no quede en el historial público
yo = api('user')
autor = { name: yo['login'], email: "#{yo['id']}+#{yo['login']}@users.noreply.github.com" }
commit = api("repos/#{REPO}/git/commits", method: 'POST', body: { message: mensaje, tree: arbol, parents: [padre], author: autor, committer: autor })['sha']
api("repos/#{REPO}/git/refs/heads/#{BRANCH}", method: 'PATCH', body: { sha: commit })

puts "Listo: #{subidos.size} archivos subidos, #{borrados.size} borrados."
puts "https://github.com/#{REPO}/commit/#{commit}"
