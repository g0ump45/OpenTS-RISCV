import unittest
from analyze_tester_log import analyze


class TesterLogTests(unittest.TestCase):
    def test_clean_exit_does_not_claim_hardware_pass(self):
        r=analyze('Architecture: riscv64\nglibc 2.43\n44 2026/11/22 15:28\nGame loop finished\nGame exit status: 0\nLauncher exit status: 0\n')
        self.assertEqual(r['status'],'COMPLETED')
        self.assertIn('does not prove',r['interpretation'])
        self.assertEqual(r['facts']['batocera'],'44')

    def test_zero_exit_with_missing_map_is_failure(self):
        self.assertEqual(analyze('Scenario ini load failed!\nGame exit status: 0\n')['status'],'FAILED')

    def test_incomplete_shutdown_is_not_clean(self):
        self.assertEqual(analyze('Game loop finished. Average FPS = 48\n')['status'],'INCOMPLETE LOG')

    def test_diagnostics_is_not_gameplay(self):
        self.assertEqual(analyze('Diagnostics complete; engine not started.\nLauncher exit status: 0\n')['status'],'DIAGNOSTICS ONLY')

    def test_runtime_version(self):
        r=analyze("version `GLIBC_2.38' not found\nLauncher exit status: 1")
        self.assertEqual(r['status'],'FAILED')
        self.assertEqual(r['facts']['missing_runtime_versions'],['GLIBC_2.38'])

    def test_quoted_runtime_version_is_extracted(self):
        r=analyze("version 'GLIBCXX_3.4.31' not found\nLauncher exit status: 1")
        self.assertEqual(r['facts']['missing_runtime_versions'],['GLIBCXX_3.4.31'])

    def test_audio_warning_is_not_crash(self):
        self.assertEqual(analyze('Audio: no output device, sound disabled\nGame exit status: 0')['status'],'COMPLETED WITH WARNINGS')

    def test_crash_and_pc(self):
        r=analyze('PortMaster: fatal signal 11.\nPortMaster: fault PC 0x1234\nGame exit status: 139')
        self.assertEqual(r['status'],'FAILED')
        self.assertEqual(r['facts']['fault_pc'],'0x1234')

    def test_last_session_wins(self):
        r=analyze('OpenTS-RISCV experimental startup old\nfatal signal 11\nOpenTS-RISCV experimental startup new\nGame exit status: 0')
        self.assertEqual(r['status'],'COMPLETED')

    def test_emulation_is_identified(self):
        r=analyze('SMOKE: presented 60 frames\nQEMU_ENGINE_STATUS=124')
        self.assertEqual(r['status'],'FAILED')
        self.assertTrue(r['facts']['emulation_markers'])

    def test_raw_secrets_and_paths_not_copied(self):
        text='password=private-value\n/home/private-person\nerror while loading shared libraries: private-path/libtest.so\nLauncher exit status: 127'
        r=str(analyze(text))
        self.assertNotIn('private-value',r)
        self.assertNotIn('private-person',r)
        self.assertNotIn('private-path',r)

    def test_empty_log_is_incomplete(self):
        self.assertEqual(analyze('')['status'],'INCOMPLETE LOG')

    def test_audio_driver_does_not_replace_video_driver(self):
        r=analyze('INFO: OpenTS display-test build SDL=2.32.10 driver=wayland\nSDL audio: driver=dummy requested=256 ms\nGame exit status: 0')
        self.assertEqual(r['facts']['video_driver'],'wayland')

    def test_failed_sdl_profile_is_not_success(self):
        self.assertEqual(analyze('SDL audio open failed: device unavailable\nAudio: no output device, sound disabled\nGame exit status: 0')['status'],'FAILED')

    def test_audio_off_is_explicit(self):
        self.assertTrue(analyze('Audio: explicitly disabled for comparison\nGame exit status: 0')['facts']['audio_disabled_for_comparison'])

    def test_sidebar_recovery_is_not_successful_playback(self):
        self.assertEqual(analyze('Sidebar movie GDI01_SB.VQA: stopped after 8 seconds without a new frame; restoring radar.\nGame exit status: 0')['status'],'FAILED')

    def test_failed_movie_restore_is_not_clean_load(self):
        self.assertEqual(analyze('Sidebar restore: invalid frame for GDI01_SB.VQA\nGame exit status: 0')['status'],'FAILED')


if __name__=='__main__': unittest.main()
