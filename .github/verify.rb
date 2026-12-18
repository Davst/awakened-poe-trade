require 'yaml'
require 'digest'

Dir.chdir('assets')
version = ENV.fetch('TAG').delete_prefix('v')
app = 'Awakened-PoE-Trade'
feeds = {
  'latest.yml' => "#{app}-Setup-#{version}.exe",
  'latest-linux.yml' => "#{app}-#{version}.AppImage",
  'latest-mac.yml' => "#{app}-#{version}-universal.dmg"
}
expected = feeds.keys + feeds.values + ["#{app}-#{version}.exe"] +
           feeds.values.reject { |f| f.end_with?('.AppImage') }.map { |f| "#{f}.blockmap" }
abort 'Unexpected package set' unless Dir.children('.').sort == expected.sort && expected.all? { |f| File.size?(f) }
feeds.each do |file, name|
  feed = YAML.safe_load(File.read(file))
  hash = Digest::SHA512.file(name).base64digest
  entry = feed.fetch('files').first
  abort "Invalid #{file}" unless feed['version'] == version && feed['path'] == name &&
    feed['sha512'] == hash && entry['url'] == name && entry['sha512'] == hash &&
    entry['size'] == File.size(name)
end
