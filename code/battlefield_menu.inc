static void Battlefield_Menu(Menu &menu){
 using namespace field2;
 auto& cfg=touch_shortcuts::settings;
 cfg.load(User_File_Write_Name("TACTICAL-CONTROLS.cfg"));
 int slot=1;
 for(;;){
  int r=menu.Show("Battlefield Controls 2.0",{
   {1,Toggle("Radial Orders",radial),110,90,420},
   {3,"Minimap: "+std::to_string(width),110,130,205},{4,"Button size: "+std::to_string(cfg.size+1),325,130,205},
   {5,"Queue per tap: "+std::to_string(batch),110,170,205},{6,"Layout "+std::to_string(slot),325,170,205},
   {7,"Save layout",110,210,205},{8,"Load layout",325,210,205},
   {9,"Customize wheel",110,250,420},{10,"How to play",110,290,420},{12,"Interface scale",110,330,420},{11,"Back",110,390,420}});
  if(!r||r==11)return;
  auto path="FIELD"+std::to_string(slot)+".cfg";
  if(r==1)radial=!radial;

  if(r==3)width=width==99?120:width==120?136:width==136?80:99;
  if(r==4)cfg.size=(cfg.size+1)%3;
  if(r==5)batch=batch==1?2:batch==2?5:1;
  if(r==6)slot=slot%4+1;
  if(r==7)menu.Message("Layout",persist(User_File_Write_Name(path.c_str()),true)&&cfg.save(User_File_Write_Name((path+".ui").c_str()))?"Saved":"Save failed");
  if(r==8){
   if(!std::ifstream(User_File_Write_Name(path.c_str()))){menu.Message("Layout","Empty slot");continue;}
   if(!persist(User_File_Write_Name(path.c_str()),false))continue;cfg.loaded=false;cfg.load(User_File_Write_Name((path+".ui").c_str()));
  }
  if(r==9)for(;;){
   std::vector<Choice> items;
   for(int i=0;i<8;i++)items.push_back({i+1,std::to_string(i+1)+"  "+labels[slots[i]],110+i%2*215,125+i/2*50,205});
   items.push_back({9,"Back",110,390,420});
   int k=menu.Show("Wheel clockwise from top",items,{"Tap a slot to cycle commands."});
   if(k<1||k>8)break;
   slots[k-1]=(slots[k-1]+1)%12;
  }
  if(r==12) Display_Settings(menu);
  if(r==10)menu.Show("Field Guide",{{1,"Back",110,390,420}},{"Tap Orders to open the wheel.","Line: select units then drag a line.","Route: tap points and toggle off.","Type selects matching units.","Queue changes how many to train.","Hold a build icon to pause or cancel.","Tap outside the wheel to close."});

  cfg.save(User_File_Write_Name("TACTICAL-CONTROLS.cfg"));persist(User_File_Write_Name("FIELD.cfg"),true);
 }
}
