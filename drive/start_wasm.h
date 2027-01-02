// Entry points of the module. The simulator loads it at start-up and calls module_init once; messages then arrive through onDispatch.
static void onDispatch(SIMCONNECT_RECV*r,DWORD,void*){ onMessage((SC_RECV*)r); }
extern "C" MSFS_CALLBACK void module_init(void){
    logFile=fopen("\\work\\n700s.log","w"); printf("Japan Shinkansen, Modul 0.10.0\n"); loadCfg(); if(!loadRoute()){printf("Streckendaten beschaedigt\n");return;}
    if(!loadPlans()){printf("Fahrplan beschaedigt\n");return;} initGates(); if(!loadStations())printf("Bahnhofsdaten fehlen\n");
    startClock((double)time(0));
    if(FAILED(SimConnect_Open(&hs,"Japan Shinkansen",0,0,0,0))){printf("SimConnect antwortet nicht\n");hs=0;return;}
    setupSession(); printf("Modul bereit, %d Gleise, %d Bahnhofsteile\n",(int)trk.size(),(int)parts.size());
    fsCommBusRegister("N700S_EFB_PING",onEfb,0); SimConnect_CallDispatch(hs,onDispatch,0); }
extern "C" MSFS_CALLBACK void module_deinit(void){ if(!hs)return; fsCommBusUnregister("N700S_EFB_PING",0); endSession(); SimConnect_Close(hs); hs=0; if(logFile)fclose(logFile); logFile=0; }
