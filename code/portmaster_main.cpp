/*******************************************************************************
 *                                O P E N  T S
 *******************************************************************************
 * SPDX-License-Identifier: GPL-3.0-or-later
 ******************************************************************************/

#include "always.h"
#include "portmaster_services.h"
#include "android_controls.h"
extern void Android_Init_Language();
#include "battlefield_preview.h"

#include "_alpha.h"
#include "_deploymentconfig.h"
#include "_keyboar.h"
#include "_map.h"
#include "_rect.h"
#include "_surface.h"
#include "_zbuffer.h"
#include "audio/audioengine.h"
#include "classfactory.h"
#include "conquer.h"
#include "deploymentconfig.h"
#include "dsurface.h"
#include "gamedirs.h"
#include "globals.h"
#include "goptions.h"
#include "init.h"
#include "keyboard.h"
#include "misc.h"
#include "sidebar.h"
#include "video.h"
#include "wwmouse.h"
#include "zbuffer.h"

#include <SDL.h>
#include <csignal>
#include <cstdint>
#include <dlfcn.h>
#include <pthread.h>
#include <ucontext.h>
#include <unistd.h>

extern bool GameInFocus;
void Reset_Surfaces();

bool WindowedMode = false;

void Emergency_Exit()
{
	AudioEngine.End();
	Reset_Surfaces();
	SDL_Quit();
	std::exit(EXIT_FAILURE);
}

namespace {
std::uintptr_t ExecutableBase = 0;
std::uintptr_t MainStackLow = 0;
std::uintptr_t MainStackHigh = 0;

template <std::size_t Size>
void Write_Crash_Value(char (&line)[Size], std::uintptr_t value)
{
	char const hex[] = "0123456789abcdef";
	for (std::size_t i = Size - 3; line[i] != 'x'; --i) {
		line[i] = hex[value & 15];
		value >>= 4;
	}
	(void)write(STDERR_FILENO, line, Size - 1);
}

void Report_Fatal_Signal(int signal, siginfo_t * info, void * context)
{
	char line[] = "PortMaster: fatal signal 00.\n";
	line[25] = '0' + signal / 10;
	line[26] = '0' + signal % 10;
	(void)write(STDERR_FILENO, line, sizeof(line) - 1);

	std::uintptr_t pc = 0;
	std::uintptr_t caller = 0;
	std::uintptr_t frame = 0;
#if defined(__aarch64__)
	auto const & machine = static_cast<ucontext_t *>(context)->uc_mcontext;
	pc = machine.pc;
	caller = machine.regs[30];
	frame = machine.regs[29];
#elif defined(__x86_64__)
	pc = static_cast<ucontext_t *>(context)->uc_mcontext.gregs[REG_RIP];
#elif defined(__riscv) && __riscv_xlen == 64
	// Linux/glibc RISC-V context: PC=0, ra=1. Do not use the AArch64
	// frame-record walk: RISC-V saves ra below the frame pointer.
	auto const & machine = static_cast<ucontext_t *>(context)->uc_mcontext;
	pc = machine.__gregs[0];
	caller = machine.__gregs[1];
#endif
	char pc_line[] = "PortMaster: fault PC 0x0000000000000000\n";
	char caller_line[] = "PortMaster: link register 0x0000000000000000\n";
	char base_line[] = "PortMaster: executable base 0x0000000000000000\n";
	char code_line[] = "PortMaster: signal code (signed 32-bit) 0x00000000\n";
	Write_Crash_Value(pc_line, pc);
	Write_Crash_Value(caller_line, caller);
	Write_Crash_Value(base_line, ExecutableBase);
	Write_Crash_Value(code_line, static_cast<std::uint32_t>(info->si_code));
	char frame_line[] = "PortMaster: frame pointer 0x0000000000000000\n";
	Write_Crash_Value(frame_line, frame);
	if (frame >= MainStackLow && frame + 2 * sizeof(std::uintptr_t) <= MainStackHigh) {
		for (unsigned depth = 0; depth < 24; ++depth) {
			auto const * record = reinterpret_cast<std::uintptr_t const *>(frame);
			std::uintptr_t const next = record[0];
			std::uintptr_t const address = record[1];
			char trace_line[] = "PortMaster: stack return 0x0000000000000000\n";
			Write_Crash_Value(trace_line, address);
			if (next <= frame || next + 2 * sizeof(std::uintptr_t) > MainStackHigh || next - frame > 1024 * 1024) {
				break;
			}
			frame = next;
		}
	}

	if (info->si_code > 0 && (signal == SIGSEGV || signal == SIGBUS || signal == SIGILL || signal == SIGFPE)) {
		char address_line[] = "PortMaster: fault address 0x0000000000000000\n";
		Write_Crash_Value(address_line, reinterpret_cast<std::uintptr_t>(info->si_addr));
	}
	// Do not re-raise from this handler: on some target libc versions the second
	// thread-directed signal obscures the original fault context in the log.
	_exit(128 + signal);
}

void Install_Crash_Reporter()
{
	pthread_attr_t attributes;
	if (pthread_getattr_np(pthread_self(), &attributes) == 0) {
		void * stack_address = nullptr;
		size_t stack_size = 0;
		if (pthread_attr_getstack(&attributes, &stack_address, &stack_size) == 0) {
			MainStackLow = reinterpret_cast<std::uintptr_t>(stack_address);
			MainStackHigh = MainStackLow + stack_size;
		}
		pthread_attr_destroy(&attributes);
	}
	Dl_info image{};
	if (dladdr(reinterpret_cast<void *>(&Install_Crash_Reporter), &image)) {
		ExecutableBase = reinterpret_cast<std::uintptr_t>(image.dli_fbase);
	}
	struct sigaction action{};
	action.sa_sigaction = Report_Fatal_Signal;
	action.sa_flags = SA_SIGINFO | SA_RESETHAND;
	sigemptyset(&action.sa_mask);
	for (int signal : {SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGABRT}) {
		sigaction(signal, &action, nullptr);
	}
}

bool OpenSurfaces()
{
	Options.ScreenWidth = VideoModeWidth;
	Options.ScreenHeight = VideoModeHeight;
	VisibleRect = Rect(0, 0, VideoModeWidth, VideoModeHeight);
	VisibleSurface = DSurface::Create_Primary();
	if (!VisibleSurface) {
		return false;
	}
	VisibleSurface->Fill(0);

	Rect const sidebar(0, 0, SidebarClass::SIDE_WIDTH, VideoModeHeight);
	Rect const tactical(0, 0, VideoModeWidth - sidebar.Width, VideoModeHeight);
	TacticalRect = Rect(0, 16, tactical.Width, tactical.Height - 16);
	if (!Allocate_Surfaces(VisibleRect, tactical, tactical, sidebar, false)) {
		return false;
	}
	LogicalSurface = HiddenSurface;
	DepthBuffer = new ZBuffer(TacticalRect);
	DepthBuffer->Set_Scroll(ZBUFFER_MAX);
	AlphaBuffer = new ABuffer(TacticalRect);
	return true;
}
}

int main(int argc, char *argv[])
{
	setvbuf(stdout, nullptr, _IOLBF, 0);
	setvbuf(stderr, nullptr, _IONBF, 0);
	fprintf(stderr, "OpenTS-RISCV experimental 20261130: startup\n");
	Install_Crash_Reporter();
	if (!Parse_Command_Line(argc, argv)) {
		return EXIT_FAILURE;
	}
	if (!Apply_Game_Directories()) {
		fprintf(stderr, "%s\n", Game_Directory_Error());
		return EXIT_FAILURE;
	}
	PortMaster_Init_Services(argv[0]);
#ifdef OPENTS_PREHARDWARE_TESTS
    if(std::getenv("OPENTS_LAB_PLATFORM_PROBE"))return PortMaster_Lab_Services();
#endif
	Android_Load_Control_Settings();
	Android_Init_Language();
	DeploymentConfig.Read_File(Data_Directory().c_str());
	Init_Search_Folders(DeploymentConfig.SearchPaths.c_str());

	if (SDL_Init(SDL_INIT_VIDEO) != 0) {
		fprintf(stderr, "SDL video initialization failed: %s\n", SDL_GetError());
		if (!SDL_getenv("OPENTS_AUTO_VIDEO") || !SDL_getenv("DISPLAY")) return EXIT_FAILURE;
		SDL_Quit();
		SDL_setenv("SDL_VIDEODRIVER", "x11", 1);
		fprintf(stderr, "Retrying SDL initialization with X11.\n");
		if (SDL_Init(SDL_INIT_VIDEO) != 0) {
			fprintf(stderr, "SDL X11 initialization failed: %s\n", SDL_GetError());
			return EXIT_FAILURE;
		}
	}

	int result = EXIT_FAILURE;
	if (Video_Init({}, 0, 0, 60) && OpenSurfaces()) {
		KeyboardClass keyboard;
		WWMouseClass mouse(nullptr);
		Keyboard = &keyboard;
		MouseCursor = &mouse;
		keyboard.Set_Mouse_Position(VideoModeWidth / 2, VideoModeHeight / 2);
		GameInFocus = true;

		RegisterClasses();
		AudioEngine.Init();

        field2::persist(User_File_Write_Name("FIELD.cfg"),false);
		int const game_status = Main_Game(argc, argv);
		AudioEngine.End();

		// Release map-owned objects while their global registries are still alive.
		Map.Shutdown();
		Reset_Surfaces();
		Keyboard = nullptr;
		MouseCursor = nullptr;
		result = game_status == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
	} else {
		fprintf(stderr, "Unable to initialize OpenTS-A drawing surfaces.\n");
		Reset_Surfaces();
	}
	SDL_Quit();
	return result;
}
