from pathlib import Path
import shutil
r=Path(__file__).resolve().parents[1];a=r.parent.parent/'OpenTS-A'
for name in ['android_lan_probe_test.cpp','android_shortcuts_test.cpp']:
    shutil.copyfile(a/'tests'/name,r/'tests'/name)
target=r/'tests/language_resources';target.mkdir(exist_ok=True)
shutil.copyfile(a/'tests/language_resources/LanguageResourcesTest.cpp',target/'LanguageResourcesTest.cpp')
p=r/'tests/prehardware/CMakeLists.txt';s=p.read_text()
s=s.replace('add_custom_target(opents-prehardware-tests', '''lab_test(lobby android_lan_probe_test.cpp android_lan.cpp)
lab_test(shortcuts android_shortcuts_test.cpp)
lab_test(language-resources language_resources/LanguageResourcesTest.cpp language_resources.cpp)
target_compile_options(lab-lobby PRIVATE -UNDEBUG)
target_compile_options(lab-shortcuts PRIVATE -UNDEBUG)
target_compile_options(lab-language-resources PRIVATE -UNDEBUG)
add_custom_target(opents-prehardware-tests''')
p.write_text(s)
p=r/'scripts/run-prehardware.py';s=p.read_text().replace("REGRESSIONS=['audio-cache'","REGRESSIONS=['lobby','shortcuts','language-resources','audio-cache'")
s=s.replace("artifacts={}\n",'''artifacts={}
    helper_dir=bins/'support';helper_dir.mkdir()
    for name in ('opents-platform.py','opents_setup.py','setup-manifests.json'):
        shutil.copy2(source/'packaging'/name,helper_dir/name)
        (helper_dir/name).chmod(0o644)
        artifacts['support/'+name]=sha(helper_dir/name)
''',1)
p.write_text(s)
# Package the target's native helper; it contains code and pinned metadata only.
p=r/'scripts/package-tester.py';s=p.read_text().replace("add(binary, 'opents-riscv/Game', True)",'''add(binary, 'opents-riscv/Game', True)
    for name in ('opents-platform.py','opents_setup.py','setup-manifests.json'):
        add(root/'packaging'/name,'opents-riscv/support/'+name)
''')
p.write_text(s)
print('Added real lobby/shortcut/language regressions and staged helper')
