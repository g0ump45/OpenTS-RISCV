from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=r/'code/android_options.cpp';s=p.read_text(encoding='utf-8')
extra='''std::string Service_Request(Menu& menu,std::string operation,std::string value={}) {
    auto request=std::async(std::launch::async,[operation,value]{return PortMaster_Service(operation,value);});
    menu.Show("Please wait",{{1,"Working...",220,395,200,false}},{"Contacting the service..."},false,[&]{return request.wait_for(std::chrono::seconds(0))==std::future_status::ready;});
    return request.get();
}
void Service_Message(Menu& menu,char const* title,std::string const& text) {
    auto lines=Wrap(text);size_t page=0;
    for(;;){auto end=std::min(page+13,lines.size());int c=menu.Show(title,{{1,"Back",110,395,200},{2,"Next",330,395,200,end<lines.size()}},std::vector<std::string>(lines.begin()+page,lines.begin()+end));if(c!=2)return;page=end<lines.size()?end:0;}
}
void Setup_Progress(Menu& menu,std::string operation,std::string value={}) {
    auto start=Service_Request(menu,operation,value);if(!start.empty()){Service_Message(menu,"Setup",start);return;}
    std::string progress="Starting...";auto next=std::chrono::steady_clock::now();bool cancel=false;
    for(;;){
        auto state=PortMaster_Service("SETUP_STATUS");auto split=state.find('\\n');std::string kind=state.substr(0,split);progress=split==std::string::npos?state:state.substr(split+1);
        if(kind=="complete"||kind=="failed"){Service_Message(menu,"Setup",progress);return;}
        std::string update;
        int result=menu.Show("Setup Progress",{{1,cancel?"Cancelling...":"Cancel",220,395,200,!cancel}},Wrap(progress),false,[&]{if(std::chrono::steady_clock::now()<next)return false;next=std::chrono::steady_clock::now()+std::chrono::seconds(2);return true;});
        if(result==0||result==1){PortMaster_Service("SETUP_CANCEL");cancel=true;}
    }
}
void Language_Menu(Menu& menu,bool download=false) {
    int c=menu.Show("Game Language",{{1,"English",150,150,340},{2,"German",150,195,340},{3,"French",150,240,340},{4,"Spanish",150,285,340},{5,"Back",220,395,200}}, {download?"Download verified game files (up to about 2 GB).":"Matching language game files must be installed."});
    if(c<1||c>4)return;char const* languages[]={"en","de","fr","es"};
    if(download){if(menu.Confirm("Download Game Data","This installs game data and needs several GB free."))Setup_Progress(menu,"SETUP_DOWNLOAD",languages[c-1]);}
    else Service_Message(menu,"Language",PortMaster_Service("LANGUAGE_SET",languages[c-1]));
}
void Touch_Settings(Menu& menu) {
    for(;;){auto c=menu.Show("Touch Controls",{
        {1,Toggle("Swap Pan / Box Drag",AndroidControls.SwapDragGestures),110,140,420},
        {2,Toggle("Touch Edge Scroll",AndroidControls.EdgeScrolling),110,185,420},
        {3,"Groups Panel: "+std::string(AndroidControls.ShortcutPlacement==0?"Hidden":AndroidControls.ShortcutPlacement==1?"Bottom":"Top"),110,230,420},
        {4,"Pan Speed: "+std::to_string(AndroidControls.PanSpeed),110,275,205},
        {5,"Double Tap: "+std::to_string(AndroidControls.DoubleTapMilliseconds)+"ms",325,275,205},
        {6,"Reset",110,350,200},{7,"Guide",330,350,200},{8,"Back",220,395,200}});
        if(c==1)AndroidControls.SwapDragGestures=!AndroidControls.SwapDragGestures;
        else if(c==2)AndroidControls.EdgeScrolling=!AndroidControls.EdgeScrolling;
        else if(c==3)AndroidControls.ShortcutPlacement=(AndroidControls.ShortcutPlacement+1)%3;
        else if(c==4)AndroidControls.PanSpeed=AndroidControls.PanSpeed%16+1;
        else if(c==5)AndroidControls.DoubleTapMilliseconds=AndroidControls.DoubleTapMilliseconds>=500?150:AndroidControls.DoubleTapMilliseconds+50;
        else if(c==6)Android_Reset_Control_Settings();
        else if(c==7)Service_Message(menu,"Touch Guide","Tap selects or orders. Double-tap selects the same type. Drag pans; second-tap drag selects a box. Swap Pan / Box Drag reverses these. Pinch zooms. A quick two-finger tap cancels/right-clicks. Hold ground for attack-move; hold a production icon to pause/cancel it. Groups + opens groups 1-9: tap to recall, hold to assign. Base centres the camera. Existing mouse and controller controls remain available.");
        else return;
        if(!Android_Save_Control_Settings())menu.Message("Touch Controls","Active settings could not be saved.");
    }
}
void Update_Menu(Menu& menu) {
    for(;;){int c=menu.Show("Updates",{{1,"Check for Updates",150,155,340},{2,"Download Verified Update",150,210,340},{3,"Back",220,395,200}}, {"Updates preserve game data, settings and saves.","Only a published stable RISC-V release is eligible.","Downloads need confirmation."});
        if(c==1)Service_Message(menu,"Updates",Service_Request(menu,"UPDATE_CHECK"));
        else if(c==2&&menu.Confirm("Download Update","Download and stage the checked update?"))Setup_Progress(menu,"UPDATE_DOWNLOAD");
        else return;
    }
}
void Extra_Features(Menu& menu) {
    for(;;){int c=menu.Show("More Features",{{1,"Touch Controls",110,150,420},{2,"Game Language",110,195,420},{3,"Import Folder / ZIP",110,240,205,!ScenarioActive},{4,"Download Game Data",325,240,205,!ScenarioActive},{5,"Updates",110,285,420,!ScenarioActive},{6,"About / Support",110,330,420},{7,"Back",220,395,200}}, {"Data setup and updates require returning to the menu."});
        if(c==1)Touch_Settings(menu);else if(c==2)Language_Menu(menu);
        else if(c==3){auto path=Compose_Chat(menu,"Game folder or ZIP path",{},true);if(!path.empty()&&menu.Confirm("Import Game Data","Import data only; keep settings and saves?"))Setup_Progress(menu,"SETUP_IMPORT",path);}
        else if(c==4)Language_Menu(menu,true);else if(c==5)Update_Menu(menu);else if(c==6)About(menu);else return;
    }
}

'''
s=s.replace('void Controls(Menu & menu)\n{',extra+'void Controls(Menu & menu)\n{',1)
s=s.replace('{9, "About OpenTS-A", 110, 354, 205}', '{9, "More Features", 110, 354, 205}',1)
s=s.replace('else if (result == 9) About(menu);','else if (result == 9) Extra_Features(menu);',1)
# Clear reporting behavior: it prepares a local text draft, never sends a message.
s=s.replace('"Open Email Draft"','"Save Report Draft"')
s=s.replace('PortMaster_Service("SETUP_CANCEL");cancel=true;','(void)PortMaster_Service("SETUP_CANCEL");cancel=true;')
# Atomic settings require explicit load/store rather than copying atomics.
s=s.replace('AndroidControls.SwapDragGestures)', 'AndroidControls.SwapDragGestures.load())').replace('AndroidControls.EdgeScrolling)', 'AndroidControls.EdgeScrolling.load())')
s=s.replace('std::to_string(AndroidControls.PanSpeed)', 'std::to_string(AndroidControls.PanSpeed.load())').replace('std::to_string(AndroidControls.DoubleTapMilliseconds)', 'std::to_string(AndroidControls.DoubleTapMilliseconds.load())')
p.write_text(s,encoding='utf-8',newline='\n')
print('More Features menu exposes touch, languages, import/download and updates')
