/* Shinkansen Live Map - EFB app for Microsoft Flight Simulator 2024. Classic script, uses the globals EFB_API and msfssdk of the EFB.
   Track data (c) OpenStreetMap contributors (ODbL). Map tiles: Geospatial Information Authority of Japan (GSI). */
(function () {
  'use strict';
  var ID = 'ShinkansenMap', ROOT = 'coui://html_ui/efb_ui/efb_apps/' + ID + '/', VERSION = '1.1.0';
  var R = {"p":[[35.6794,139.76728],[35.67822,139.76648],[35.67589,139.76462],[35.67503,139.76365],[35.67359,139.76169],[35.67283,139.76091],[35.67164,139.76014],[35.66885,139.75862],[35.6677,139.75841],[35.66286,139.75887],[35.66098,139.75876],[35.65567,139.75759],[35.6521,139.75646],[35.65052,139.75567],[35.64939,139.75478],[35.64826,139.75336],[35.64421,139.74531],[35.64347,139.74436],[35.64261,139.74376],[35.64166,139.74347],[35.63914,139.7433],[35.63746,139.74295],[35.63425,139.74186],[35.63075,139.74047],[35.62219,139.73842],[35.62017,139.73786],[35.61924,139.73745],[35.61811,139.73656],[35.6172,139.73535],[35.61674,139.73416],[35.61642,139.73211],[35.61615,139.73118],[35.61559,139.73019],[35.61477,139.72934],[35.61352,139.72847],[35.60996,139.72635],[35.60786,139.72466],[35.60667,139.72389],[35.60476,139.72292],[35.59808,139.71996],[35.59658,139.71898],[35.59517,139.7173],[35.59434,139.71547],[35.58378,139.6783],[35.57976,139.66678],[35.57927,139.66573],[35.57863,139.66481],[35.57793,139.66413],[35.57722,139.66365],[35.57646,139.66332],[35.57566,139.66315],[35.57432,139.66322],[35.57076,139.66439],[35.56924,139.66461],[35.56825,139.66454],[35.56711,139.66427],[35.56465,139.6632],[35.56293,139.66201],[35.55997,139.65934],[35.55831,139.65803],[35.54184,139.64718],[35.51835,139.63008],[35.51621,139.62827],[35.51438,139.62632],[35.50076,139.60938],[35.49388,139.60148],[35.49018,139.59698],[35.48879,139.59512],[35.48762,139.5933],[35.48651,139.59131],[35.48548,139.58911],[35.48463,139.58693],[35.48362,139.58364],[35.48046,139.57091],[35.4794,139.56788],[35.47812,139.56498],[35.47584,139.56089],[35.45317,139.52274],[35.45195,139.52056],[35.45099,139.51857],[35.44964,139.5151],[35.44722,139.50705],[35.44633,139.50441],[35.43098,139.46259],[35.40963,139.41535],[35.3894,139.36936],[35.38772,139.36573],[35.38656,139.36363],[35.38487,139.36106],[35.35619,139.32119],[35.35457,139.31929],[35.35283,139.31754],[35.3365,139.30203],[35.32628,139.29093],[35.32468,139.289],[35.32351,139.28733],[35.31701,139.27639],[35.31442,139.27177],[35.31354,139.26985],[35.31284,139.26795],[35.30235,139.23121],[35.30148,139.22844],[35.30047,139.22586],[35.28044,139.1825],[35.27927,139.18029],[35.27783,139.1779],[35.27638,139.1758],[35.27469,139.17367],[35.27229,139.17102],[35.26371,139.16214],[35.25641,139.15483],[35.25461,139.15337],[35.24623,139.14714],[35.24338,139.14527],[35.24098,139.14403],[35.23893,139.14319],[35.23073,139.14027],[35.22661,139.1391],[35.19078,139.13412],[35.18866,139.13366],[35.18657,139.133],[35.18462,139.13217],[35.18288,139.13126],[35.17972,139.12916],[35.17604,139.12621],[35.14329,139.09585],[35.13952,139.09267],[35.13641,139.09093],[35.13428,139.09006],[35.11281,139.08404],[35.11024,139.08303],[35.10761,139.08137],[35.10537,139.07933],[35.1032,139.07656],[35.10127,139.07339],[35.10015,139.07076],[35.09956,139.06845],[35.09922,139.06563],[35.09928,139.06266],[35.1083,138.97974],[35.10901,138.97443],[35.10955,138.97199],[35.11108,138.96729],[35.11702,138.95055],[35.118,138.94833],[35.12461,138.93615],[35.12549,138.93436],[35.12622,138.93259],[35.12681,138.93087],[35.1273,138.92898],[35.12803,138.92468],[35.12817,138.92062],[35.12785,138.91669],[35.12704,138.91095],[35.12579,138.90329],[35.12337,138.88976],[35.12297,138.88639],[35.12283,138.88354],[35.12289,138.88101],[35.12314,138.87762],[35.12623,138.84077],[35.1267,138.83686],[35.12724,138.8343],[35.12806,138.83163],[35.12896,138.82935],[35.13,138.8273],[35.13112,138.82544],[35.13217,138.82394],[35.13751,138.8174],[35.13895,138.81544],[35.14059,138.81268],[35.142,138.80949],[35.14381,138.80351],[35.15433,138.76633],[35.15531,138.76198],[35.15588,138.75753],[35.15602,138.75347],[35.15579,138.7492],[35.15198,138.71777],[35.15023,138.69821],[35.14977,138.69541],[35.14914,138.69266],[35.14838,138.69008],[35.14532,138.68104],[35.14458,138.6781],[35.14395,138.67478],[35.13979,138.64867],[35.1391,138.64246],[35.13689,138.61821],[35.13636,138.61498],[35.13552,138.61184],[35.13472,138.60975],[35.13233,138.60472],[35.11375,138.56376],[35.11215,138.56071],[35.10964,138.55684],[35.10732,138.55407],[35.10169,138.54844],[35.09054,138.53785],[35.08615,138.53383],[35.08168,138.53012],[35.07673,138.52574],[35.04716,138.50033],[35.04448,138.49791],[35.04253,138.49579],[35.04068,138.49324],[35.034,138.48247],[35.03213,138.4798],[35.0143,138.4587],[35.01274,138.45672],[35.01139,138.4548],[34.99193,138.42442],[34.97995,138.40602],[34.97818,138.40271],[34.97555,138.3967],[34.97304,138.39187],[34.96918,138.38484],[34.96721,138.38199],[34.9656,138.38024],[34.95367,138.36855],[34.9512,138.36656],[34.94869,138.36507],[34.94553,138.36379],[34.94244,138.36312],[34.9401,138.36296],[34.933,138.36297],[34.92969,138.36253],[34.92768,138.36196],[34.92572,138.36116],[34.92407,138.36029],[34.92209,138.35899],[34.91535,138.35392],[34.91336,138.35222],[34.88486,138.32362],[34.88222,138.32048],[34.87067,138.30539],[34.83108,138.24613],[34.80734,138.2118],[34.8054,138.20877],[34.80437,138.20683],[34.80337,138.20462],[34.80195,138.20046],[34.776,138.11013],[34.77533,138.10762],[34.7745,138.10379],[34.77385,138.09903],[34.77179,138.07851],[34.77158,138.07413],[34.77123,138.05973],[34.77133,138.05666],[34.77173,138.05307],[34.77212,138.05103],[34.7735,138.04523],[34.77394,138.04265],[34.77418,138.03969],[34.77412,138.03618],[34.77378,138.03324],[34.77324,138.03058],[34.77042,138.02142],[34.76973,138.01869],[34.76914,138.01514],[34.76827,138.00741],[34.76725,138.00274],[34.76385,137.99186],[34.76207,137.98669],[34.75184,137.96062],[34.74709,137.94507],[34.74575,137.94136],[34.74455,137.9389],[34.73977,137.93025],[34.7379,137.92636],[34.73633,137.92253],[34.73021,137.90625],[34.72871,137.90275],[34.72696,137.89915],[34.72384,137.89365],[34.72075,137.88906],[34.71854,137.88618],[34.71396,137.88074],[34.71211,137.87804],[34.7111,137.87623],[34.71007,137.87391],[34.70928,137.8717],[34.70866,137.8694],[34.70782,137.86479],[34.70339,137.83606],[34.70289,137.82971],[34.70267,137.81806],[34.70281,137.81455],[34.7033,137.81087],[34.70767,137.79181],[34.70816,137.78913],[34.7085,137.78642],[34.7087,137.78214],[34.70873,137.76521],[34.70867,137.7617],[34.70845,137.7583],[34.70707,137.74666],[34.70593,137.74169],[34.70484,137.73796],[34.70398,137.73578],[34.70279,137.73346],[34.70152,137.73147],[34.69762,137.72614],[34.69664,137.72457],[34.69566,137.72272],[34.69469,137.72049],[34.69392,137.71826],[34.69332,137.71596],[34.69289,137.7136],[34.69259,137.71066],[34.69256,137.70758],[34.69433,137.68748],[34.69437,137.68319],[34.69412,137.67847],[34.69357,137.67214],[34.69257,137.66611],[34.69139,137.66126],[34.68855,137.65153],[34.68804,137.64919],[34.68766,137.64671],[34.68745,137.64442],[34.68734,137.64156],[34.68685,137.62079],[34.68686,137.61651],[34.68728,137.6127],[34.6882,137.60879],[34.68912,137.60617],[34.69308,137.59642],[34.69384,137.59396],[34.69445,137.59108],[34.69477,137.58848],[34.69488,137.58595],[34.69454,137.57497],[34.69457,137.57145],[34.69488,137.56774],[34.69554,137.56386],[34.70336,137.53472],[34.71218,137.49551],[34.72633,137.43529],[34.7297,137.42184],[34.73059,137.41919],[34.73174,137.41658],[34.73311,137.41413],[34.74445,137.39567],[34.74596,137.39349],[34.74757,137.39158],[34.74918,137.38999],[34.75232,137.38723],[34.75507,137.38515],[34.75793,137.38354],[34.76857,137.37816],[34.77025,137.37712],[34.77193,137.37585],[34.7742,137.37368],[34.78157,137.3653],[34.78345,137.36278],[34.78496,137.36019],[34.78627,137.35731],[34.80062,137.32257],[34.80227,137.31929],[34.81118,137.30331],[34.81234,137.30083],[34.81323,137.29842],[34.8142,137.29442],[34.81466,137.29051],[34.81515,137.27007],[34.81533,137.26744],[34.81576,137.26452],[34.81626,137.26207],[34.81727,137.2582],[34.81823,137.25536],[34.82008,137.25108],[34.82176,137.24796],[34.8309,137.23395],[34.83195,137.23217],[34.83292,137.23019],[34.84207,137.20751],[34.85621,137.16804],[34.85719,137.16582],[34.85813,137.16407],[34.85935,137.16217],[34.86071,137.16042],[34.86273,137.15824],[34.86867,137.15272],[34.9791,137.0511],[34.98374,137.0464],[34.98754,137.04187],[34.99117,137.03686],[35.03869,136.96367],[35.04019,136.96162],[35.04167,136.95986],[35.04433,136.95705],[35.04568,136.95578],[35.04791,136.95392],[35.05015,136.9523],[35.06581,136.9424],[35.08701,136.93088],[35.09646,136.92603],[35.09855,136.92475],[35.10037,136.92334],[35.10201,136.92179],[35.10352,136.92007],[35.1049,136.91819],[35.10604,136.91635],[35.10718,136.91411],[35.11411,136.89907],[35.11588,136.8959],[35.11735,136.89382],[35.11892,136.89201],[35.1207,136.89033],[35.1226,136.88887],[35.12486,136.88752],[35.12723,136.88648],[35.12951,136.88585],[35.13184,136.88557],[35.13337,136.88558],[35.13489,136.88575],[35.14833,136.88807],[35.15076,136.88808],[35.15353,136.88766],[35.15733,136.88681],[35.16409,136.88499],[35.1655,136.88427],[35.1684,136.88229],[35.17121,136.88081],[35.17239,136.88027],[35.1749,136.87941],[35.1769,136.87841],[35.17852,136.87747],[35.17995,136.87632],[35.18349,136.87275],[35.18764,136.86822],[35.1888,136.86717],[35.19032,136.86623],[35.19423,136.86455],[35.19572,136.8638],[35.19723,136.86282],[35.19872,136.86158],[35.20007,136.86014],[35.20106,136.85887],[35.20456,136.85314],[35.20641,136.85075],[35.2083,136.84888],[35.21638,136.8421],[35.21816,136.84025],[35.21976,136.83817],[35.2212,136.83592],[35.22234,136.83368],[35.22344,136.83091],[35.2242,136.82833],[35.2249,136.82469],[35.22648,136.8112],[35.22719,136.80779],[35.22817,136.80461],[35.22946,136.80146],[35.23872,136.78198],[35.23987,136.77975],[35.24115,136.77762],[35.2425,136.77571],[35.24424,136.77364],[35.24591,136.77197],[35.24791,136.77029],[35.28157,136.74679],[35.28426,136.74459],[35.28655,136.74212],[35.28865,136.73912],[35.2903,136.73597],[35.30154,136.70992],[35.30522,136.70049],[35.30616,136.69849],[35.30746,136.69611],[35.30917,136.69356],[35.31047,136.69189],[35.3328,136.66589],[35.33508,136.66263],[35.33702,136.65893],[35.34243,136.64565],[35.34352,136.64275],[35.34455,136.63923],[35.34524,136.63548],[35.34564,136.63156],[35.3484,136.59688],[35.34962,136.56349],[35.34992,136.56022],[35.35057,136.55657],[35.35105,136.55468],[35.35192,136.55203],[35.35283,136.54976],[35.35389,136.54759],[35.35545,136.5449],[35.36354,136.53212],[35.3649,136.52953],[35.36599,136.527],[35.36708,136.52375],[35.36791,136.52015],[35.36919,136.51128],[35.36944,136.50745],[35.36937,136.50492],[35.36908,136.5022],[35.36859,136.49963],[35.36789,136.49713],[35.36664,136.49373],[35.35979,136.47665],[35.35857,136.47299],[35.35784,136.46993],[35.35688,136.46479],[35.35654,136.46229],[35.35637,136.45944],[35.35643,136.45703],[35.35677,136.45387],[35.35866,136.4438],[35.35917,136.43989],[35.35955,136.43541],[35.36156,136.40594],[35.36215,136.39906],[35.36288,136.39498],[35.3662,136.38082],[35.3669,136.3764],[35.36711,136.37377],[35.36722,136.36916],[35.36724,136.36663],[35.36714,136.36454],[35.36645,136.35945],[35.36581,136.35647],[35.35953,136.33729],[35.35492,136.31798],[35.35432,136.31615],[35.35355,136.31429],[35.35176,136.31099],[35.35019,136.30873],[35.348,136.30628],[35.33937,136.29855],[35.33802,136.29745],[35.3359,136.29602],[35.33436,136.29512],[35.33194,136.29394],[35.32854,136.29288],[35.31495,136.28959],[35.30068,136.2839],[35.29772,136.28297],[35.2946,136.28245],[35.26561,136.27886],[35.26365,136.27855],[35.26162,136.27804],[35.25955,136.2773],[35.25737,136.27628],[35.2331,136.26345],[35.23104,136.26211],[35.22842,136.25998],[35.19173,136.22561],[35.17062,136.20965],[35.15389,136.19717],[35.15087,136.1944],[35.14852,136.19168],[35.14706,136.18959],[35.14563,136.18719],[35.13489,136.16768],[35.13228,136.16241],[35.12012,136.13297],[35.10967,136.11052],[35.09588,136.07619],[35.09322,136.0702],[35.09156,136.0668],[35.08949,136.06294],[35.08691,136.05857],[35.06911,136.03094],[35.0661,136.027],[35.06331,136.02389],[35.02209,135.98236],[35.01907,135.9796],[35.00255,135.96549],[34.99949,135.96261],[34.99471,135.95696],[34.97541,135.93328],[34.97412,135.93145],[34.97307,135.92967],[34.97208,135.9277],[34.97124,135.92564],[34.97051,135.92339],[34.96995,135.92107],[34.96958,135.91881],[34.96936,135.91652],[34.96934,135.91289],[34.96989,135.90402],[34.97028,135.90109],[34.97248,135.88941],[34.97492,135.87208],[34.98085,135.81938],[34.98109,135.8151],[34.9813,135.80015],[34.98147,135.79709],[34.98203,135.7933],[34.98522,135.77559],[34.98547,135.77308],[34.98546,135.7711],[34.98516,135.76639],[34.98463,135.76049],[34.98454,135.74994],[34.98486,135.74579],[34.98468,135.74349],[34.9832,135.73761],[34.98233,135.73496],[34.98138,135.73284],[34.97727,135.72483],[34.9762,135.72321],[34.975,135.72172],[34.97384,135.7205],[34.97238,135.71922],[34.97089,135.7182],[34.96942,135.71738],[34.96797,135.71677],[34.96632,135.71626],[34.96188,135.71538],[34.95803,135.71492],[34.93106,135.71413],[34.92531,135.71416],[34.92342,135.71402],[34.92164,135.7137],[34.9198,135.71319],[34.91707,135.71207],[34.91441,135.71047],[34.91194,135.70846],[34.90978,135.70615],[34.90808,135.70387],[34.90676,135.70165],[34.90314,135.6947],[34.90185,135.69273],[34.90041,135.69091],[34.89871,135.68911],[34.89451,135.68516],[34.89062,135.68107],[34.88505,135.67569],[34.86237,135.65178],[34.85944,135.64924],[34.83924,135.63399],[34.82682,135.62406],[34.80515,135.60651],[34.80285,135.6044],[34.80057,135.60193],[34.7924,135.59169],[34.78351,135.58128],[34.76211,135.55474],[34.7528,135.54453],[34.75066,135.54173],[34.74961,135.53994],[34.7486,135.53786],[34.74775,135.53568],[34.74702,135.53331],[34.74633,135.53001],[34.74493,135.51971],[34.74462,135.51834],[34.74416,135.51702],[34.74342,135.51552],[34.74248,135.51418],[34.7376,135.50899],[34.73675,135.50786],[34.73437,135.50244],[34.7329,135.49807],[34.7311,135.49153],[34.72914,135.48612],[34.72337,135.4683],[34.72305,135.46626],[34.72305,135.46408],[34.72337,135.46215],[34.72398,135.46021],[34.7255,135.45764],[34.72765,135.45568],[34.74943,135.44338],[34.75314,135.44069],[34.7562,135.43782],[34.75831,135.43543],[34.76032,135.43278],[34.76204,135.43011],[34.76379,135.4268],[34.76604,135.42132],[34.76705,135.41792],[34.76781,135.41455],[34.76836,135.41111],[34.76863,135.40795],[34.76864,135.40117],[34.76482,135.36182],[34.76456,135.35735],[34.76472,135.3509],[34.76598,135.33896],[34.76627,135.33426],[34.76622,135.32912],[34.76582,135.32455],[34.76478,135.31844],[34.76318,135.31252],[34.74006,135.24149],[34.73743,135.23466],[34.73581,135.23138],[34.73405,135.22833],[34.73012,135.22278],[34.72737,135.21964],[34.71146,135.2027],[34.7091,135.19985],[34.70736,135.1972],[34.70592,135.19455],[34.70492,135.1921],[34.70413,135.18954],[34.70281,135.1834],[34.69656,135.14486],[34.68078,135.07966],[34.66531,135.00314],[34.66477,134.99815],[34.66473,134.9929],[34.66694,134.95995],[34.66828,134.94936],[34.66949,134.94398],[34.67042,134.94113],[34.67166,134.93809],[34.67302,134.93539],[34.67467,134.93265],[34.69559,134.90567],[34.69869,134.9007],[34.70563,134.88701],[34.70801,134.88303],[34.72219,134.86366],[34.73258,134.84757],[34.76299,134.80404],[34.77664,134.78677],[34.78692,134.77031],[34.79027,134.76618],[34.80838,134.747],[34.81106,134.74391],[34.81376,134.7401],[34.81758,134.73388],[34.81919,134.73097],[34.82052,134.72799],[34.82165,134.72489],[34.82252,134.72178],[34.82314,134.7187],[34.82367,134.7147],[34.82857,134.67199],[34.83097,134.63896],[34.83106,134.63535],[34.83093,134.6313],[34.82818,134.60348],[34.82794,134.59824],[34.82801,134.59408],[34.83001,134.56507],[34.83005,134.55917],[34.82957,134.55417],[34.82866,134.54948],[34.82128,134.5255],[34.82018,134.52076],[34.81951,134.51635],[34.81751,134.49053],[34.81755,134.48561],[34.81875,134.46574],[34.81894,134.46027],[34.81865,134.45438],[34.81765,134.44793],[34.81589,134.4415],[34.81364,134.4359],[34.78786,134.38698],[34.78491,134.37996],[34.78321,134.37466],[34.78056,134.36284],[34.77962,134.35648],[34.7793,134.35158],[34.77789,134.3144],[34.77759,134.3107],[34.77702,134.30682],[34.77615,134.3028],[34.77521,134.29949],[34.75618,134.23991],[34.75437,134.23304],[34.75364,134.22853],[34.75324,134.2244],[34.75086,134.18598],[34.75034,134.18176],[34.74949,134.17773],[34.74766,134.17191],[34.73378,134.13632],[34.73169,134.13015],[34.73023,134.12462],[34.71649,134.06531],[34.70873,134.0394],[34.70732,134.03573],[34.70565,134.03211],[34.69045,134.00302],[34.68879,133.99913],[34.68734,133.99453],[34.68646,133.99063],[34.68593,133.98708],[34.68103,133.93235],[34.68038,133.92895],[34.67973,133.92739],[34.67883,133.92589],[34.67677,133.92378],[34.67483,133.92265],[34.66832,133.91977],[34.66449,133.91713]],"s":[["Tokyo",35.6794,139.76728],["Shinagawa",35.62827,139.73988],["Shin-Yokohama",35.50611,139.61606],["Odawara",35.25476,139.15348],["Atami",35.10314,139.07648],["Mishima",35.12655,138.90804],["Shin-Fuji",35.14182,138.66162],["Shizuoka",34.97096,138.38802],["Kakegawa",34.7689,138.01296],["Hamamatsu",34.70285,137.73354],["Toyohashi",34.76442,137.38028],["Mikawa-Anjo",34.96991,137.05958],["Nagoya",35.17196,136.88044],["Gifu-Hashima",35.31691,136.68437],["Maibara",35.31323,136.28897],["Kyoto",34.98456,135.75709],["Shin-Osaka",34.7329,135.49807],["Shin-Kobe",34.7062,135.19511],["Nishi-Akashi",34.66712,134.95833],["Himeji",34.82665,134.68858],["Aioi",34.81835,134.47229],["Okayama",34.66449,133.91713]]};
  var TYPE = ['Nozomi', 'Hikari', 'Hikari', 'Hikari', 'Kodama'], TCOL = ['#b8860b', '#c0392b', '#c0392b', '#c0392b', '#1f6fb2'], COL = ['#0b5cad', '#c2410c'], INK = '#17242e', GRN = '#0f7b4f';
  var DAY = { bg: '#e9eef1', rim: '#ffffff', line: '#33434f', ink: '#17242e', halo: '#ffffff', st: '#ffffff', stR: '#17242e', grn: '#0f7b4f', area: 'rgba(15,123,79,0.08)', col: COL, tcol: TCOL };
  var NIGHT = { bg: '#0e161d', rim: '#0e161d', line: '#a9bccb', ink: '#e6edf2', halo: '#0b1218', st: '#0e161d', stR: '#d5e0e8', grn: '#35c48a', area: 'rgba(53,196,138,0.10)', col: ['#4d9ff0', '#ff8a4c'], tcol: ['#e8b93a', '#ff6b5e', '#ff6b5e', '#ff6b5e', '#5fa8ee'] };
  var TX = {
    en: { app: 'Shinkansen Live Map', lang: 'DE', wait: 'Waiting for the trains. Start a flight first.', live: 'Live, trains appear around your camera', lost: 'No new data. Is the simulator paused?', all: 'Whole line', cam: 'My camera', fol: 'Follow', near: 'Trains near you', stations: 'Stations', trains: 'Trains', to: 'to ', in: 'in ', now: 'now', min: ' min', h: ' h ', at: 'standing at ', next: 'next stop ', end: 'arriving', tun: 'in a tunnel', shown: 'in the sim', dep: 'departs', arr: 'arrives', board: 'Next trains', none: 'No train in the next hours', pass: 'passes without stopping', term: 'ends here', local: 'Simulator time', pick: 'Tap a station or a train', toO: 'Towards Okayama', toT: 'Towards Tokyo', stand: 'at the platform', day: 'Night: off', night: 'Night: on', auto: 'Night: auto', edit: ' (colours changed)', attr: 'Map: GSI Japan \u00b7 Track: \u00a9 OpenStreetMap contributors' },
    de: { app: 'Shinkansen Live-Karte', lang: 'EN', wait: 'Warte auf die Z\u00fcge. Starte zuerst einen Flug.', live: 'Live, Z\u00fcge erscheinen rund um deine Kamera', lost: 'Keine neuen Daten. Ist der Simulator pausiert?', all: 'Ganze Strecke', cam: 'Meine Kamera', fol: 'Verfolgen', near: 'Z\u00fcge in deiner N\u00e4he', stations: 'Bahnh\u00f6fe', trains: 'Z\u00fcge', to: 'nach ', in: 'in ', now: 'jetzt', min: ' min', h: ' h ', at: 'h\u00e4lt in ', next: 'n\u00e4chster Halt ', end: 'Ankunft', tun: 'im Tunnel', shown: 'im Simulator', dep: 'Abfahrt', arr: 'Ankunft', board: 'N\u00e4chste Z\u00fcge', none: 'Kein Zug in den n\u00e4chsten Stunden', pass: 'f\u00e4hrt ohne Halt durch', term: 'endet hier', local: 'Simulatorzeit', pick: 'Tippe einen Bahnhof oder einen Zug an', toO: 'Richtung Okayama', toT: 'Richtung Tokio', stand: 'am Bahnsteig', day: 'Nacht: aus', night: 'Nacht: an', auto: 'Nacht: Auto', edit: ' (Farben ge\u00e4ndert)', attr: 'Karte: GSI Japan \u00b7 Strecke: \u00a9 OpenStreetMap-Mitwirkende' }
  };
  function mx(o) { return (o + 180) / 360; }
  function my(a) { return 0.5 - Math.log(Math.tan(Math.PI / 4 + a * Math.PI / 360)) / 2 / Math.PI; }
  function km(a, b) { var k = Math.PI / 180, x = (b[1] - a[1]) * Math.cos((a[0] + b[0]) / 2 * k), y = b[0] - a[0]; return Math.sqrt(x * x + y * y) * 111.195; }
  function el(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function clear(e) { while (e.firstChild) e.removeChild(e.firstChild); }
  // the line once in map units, thinned for every second zoom step, so that far out only a few points are drawn
  var LINE = [], FIT = [9, -9, 9, -9];
  (function () {
    var P = R.p.map(function (p) { return [mx(p[1]), my(p[0])]; }); P.forEach(function (q) { FIT[0] = Math.min(FIT[0], q[0]); FIT[1] = Math.max(FIT[1], q[0]); FIT[2] = Math.min(FIT[2], q[1]); FIT[3] = Math.max(FIT[3], q[1]); });
    for (var k = 5; k <= 19; k += 2) { var e = 1.2 / 256 / Math.pow(2, k + 1), o = [], l = null; P.forEach(function (q, i) { if (!l || i === P.length - 1 || Math.abs(q[0] - l[0]) + Math.abs(q[1] - l[1]) > e) { o.push(q[0], q[1]); l = q; } }); LINE.push(o); }
  })();
  // which ways of changing colours does this browser know? Tried once on a tiny canvas; without them the map is only covered with a dark tint
  var MODES = null;
  function modes() {
    if (MODES) return MODES; MODES = {};
    try { var c = document.createElement('canvas'); c.width = c.height = 2; var g = c.getContext('2d'); [['difference', '#ffffff', '#c0d0e0', [63, 47, 31]], ['color', '#5f86ad', '#404040', null], ['lighter', '#101820', '#202020', [48, 56, 64]]].forEach(function (m) { g.globalCompositeOperation = 'source-over'; g.fillStyle = m[2]; g.fillRect(0, 0, 2, 2); g.globalCompositeOperation = m[0]; if (g.globalCompositeOperation !== m[0]) return; g.fillStyle = m[1]; g.fillRect(0, 0, 2, 2); var p = g.getImageData(0, 0, 1, 1).data; MODES[m[0]] = m[3] ? Math.abs(p[0] - m[3][0]) + Math.abs(p[1] - m[3][1]) + Math.abs(p[2] - m[3][2]) < 12 : p[2] > p[0] + 8 && p[2] < 160; }); } catch (e) { MODES = {}; }
    return MODES;
  }
  function two(n) { return (n < 10 ? '0' : '') + n; }

  // ------------------------------------------------------------ link to the module
  var bus = null, latest = null, latestAt = 0, station = -1, open = false, pingTimer = null;
  function ping() { if (bus && open) { try { bus.callWasm('N700S_EFB_PING', String(station)); } catch (e) { console.warn('ShinkansenMap: ping failed', e); } } }
  function connect() {
    if (bus) return;
    try {
      if (typeof RegisterCommBusListener === 'function') bus = RegisterCommBusListener(ping);
      else if (typeof RegisterViewListener === 'function') { var raw = RegisterViewListener('JS_LISTENER_COMM_BUS', ping); bus = { callWasm: function (n, t) { raw.call('CALL_WASM', n, t); }, on: function (n, f) { raw.on(n, f); } }; }
      if (bus) bus.on('N700S_EFB_STATE', function (t) { try { latest = JSON.parse(String(t).replace(/\0+$/, '')); latestAt = Date.now(); } catch (e) { console.warn('ShinkansenMap: bad data', e); } });
    } catch (e) { console.warn('ShinkansenMap: no connection to the module', e); }
  }

  // ------------------------------------------------------------ map and panel, plain DOM inside one element
  function Karte(root) {
    var self = this, lang = 'en'; try { if (typeof GetStoredData === 'function' && GetStoredData('N700S_EFB_LANG') === 'de') lang = 'de'; } catch (e) { /* default */ }
    var T = TX[lang], W = 0, H = 0, z = 7, cx = 0, cy = 0, sel = null, follow = false, view = 'trains', fitted = false, dirty = true, live = true, seen = 0, tiles = {}, count = 0, loading = 0, stamp = 0, drag = null, sig = '', painted = 0, pan = false, mode = 'auto', dark = false, C = DAY;
    try { if (typeof GetStoredData === 'function') { var gm = GetStoredData('N700S_EFB_MODE'); if (gm === 'day' || gm === 'night') mode = gm; } } catch (e) { /* default */ }
    clear(root); root.className = 'tkd';
    var map = el('div', 'tkd-map', null, root), lay = el('div', 'tkd-lay', null, map), cb = el('canvas', 'tkd-cv', null, lay), cv = el('canvas', 'tkd-cv', null, lay), gb = cb.getContext('2d'), gt = cv.getContext('2d'), g = gb, ctl = el('div', 'tkd-ctl', null, map), att = el('div', 'tkd-att', '', map);
    var side = el('div', 'tkd-side', null, root), head = el('div', 'tkd-head', null, side), ttl = el('div', 'tkd-title', '', head), stat = el('div', 'tkd-stat', '', head), tabs = el('div', 'tkd-tabs', null, side), body = el('div', 'tkd-body', null, side);
    function btn(p, cls, f) { var b = el('div', 'tkd-btn ' + cls, '', p); b.addEventListener('click', function (e) { e.stopPropagation(); f(); }); return b; }
    var bF = btn(ctl, '', function () { if (!follow && !sel && latest && latest.t.length) pickTrain(sorted()[0], true); follow = !follow && !!sel; upd(); });
    var bC = btn(ctl, '', function () { follow = false; if (latest) go(latest.cam[0], latest.cam[1], 11); upd(); }), bA = btn(ctl, '', function () { follow = false; fit(); upd(); });
    var bP = btn(ctl, 'tkd-sq', function () { zoom(1); }), bM = btn(ctl, 'tkd-sq', function () { zoom(-1); }); bP.textContent = '+'; bM.textContent = '\u2212';
    var bT = btn(tabs, 'tkd-tab', function () { view = 'trains'; setStation(-1); panel(true); }), bS = btn(tabs, 'tkd-tab', function () { view = 'stations'; setStation(-1); panel(true); }), bL = btn(tabs, 'tkd-tab tkd-lang', function () { lang = lang === 'en' ? 'de' : 'en'; T = TX[lang]; try { if (typeof SetStoredData === 'function') SetStoredData('N700S_EFB_LANG', lang); } catch (e) { /* not kept */ } upd(); panel(true); }), bN = btn(tabs, 'tkd-tab tkd-mode', function () { mode = mode === 'auto' ? 'night' : mode === 'night' ? 'day' : 'auto'; try { if (typeof SetStoredData === 'function') SetStoredData('N700S_EFB_MODE', mode); } catch (e) { /* not kept */ } theme(true); upd(); panel(true); });
    // day or night colours; "auto" follows the sun in the simulator
    function theme(force) {
      var n = dark; if (mode === 'auto') { try { var v = SimVar.GetSimVarValue('E:TIME OF DAY', 'Enum'); if (typeof v === 'number' && v >= 0 && v <= 3) n = v >= 2; } catch (e) { n = false; } } else n = mode === 'night';
      if (n === dark && !force) return; dark = n; C = dark ? NIGHT : DAY; root.classList.toggle('tkd-night', dark); dirty = live = true; if (!force) { upd(); panel(true); }
    }
    function sc() { return 256 * Math.pow(2, z); }
    function px(a, o) { return [(mx(o) - cx) * sc() + W / 2, (my(a) - cy) * sc() + H / 2]; }
    function key(t) { return t[0] + ':' + t[2]; }
    function name(i) { return i < 0 ? '' : (lang === 'de' && R.s[i][0] === 'Tokyo') ? 'Tokio' : R.s[i][0]; }
    function wait(s) { if (s < 30) return T.now; var m = Math.round(s / 60); if (m < 1) m = 1; return T.in + (m < 60 ? m + T.min : Math.floor(m / 60) + T.h + two(m % 60) + T.min); }
    function clock(s) { var t = 0; try { t = SimVar.GetSimVarValue('E:LOCAL TIME', 'seconds'); } catch (e) { return ''; } if (typeof t !== 'number' || !isFinite(t)) return ''; var m = Math.floor((((t + s) % 86400) + 86400) % 86400 / 60); return two(Math.floor(m / 60)) + ':' + two(m % 60); }
    function train() { if (!sel || !latest) return null; for (var i = 0; i < latest.t.length; i++) if (key(latest.t[i]) === sel) return latest.t[i]; return null; }
    function sorted() { var c = latest.cam, L = latest.t.slice(); L.sort(function (a, b) { return km(c, [a[3], a[4]]) - km(c, [b[3], b[4]]); }); return L; }
    function go(a, o, zz) { cx = mx(o); cy = my(a); if (zz && z < zz) z = zz; dirty = true; }
    function fit() { cx = (FIT[0] + FIT[1]) / 2; cy = (FIT[2] + FIT[3]) / 2; z = Math.max(5, Math.min(13, Math.log(Math.min((W * 0.88) / (FIT[1] - FIT[0]), (H * 0.8) / (FIT[3] - FIT[2])) / 256) / Math.LN2)); dirty = true; }
    function zoom(d, x, y) { if (x === undefined) { x = W / 2; y = H / 2; } var a = cx + (x - W / 2) / sc(), b = cy + (y - H / 2) / sc(); z = Math.max(5, Math.min(18, z + d)); cx = a - (x - W / 2) / sc(); cy = b - (y - H / 2) / sc(); dirty = true; }
    function setStation(i) { if (station !== i) { station = i; ping(); } }
    function pickTrain(t, center) { sel = key(t); view = 'train'; setStation(-1); if (center) go(t[3], t[4], 12); panel(true); dirty = true; }
    function pickStation(i, center) { sel = null; follow = false; view = 'station'; setStation(i); if (center) go(R.s[i][1], R.s[i][2], 12); upd(); panel(true); dirty = true; }
    // a tile is only loaded while it is in view, eight at a time; the least recently used ones go first
    function tile(Z, x, y, load) {
      var k = Z + '/' + x + '/' + y, t = tiles[k]; if (t && t.bad && Date.now() - t.bad > 15000) { delete tiles[k]; count--; t = null; }
      if (!t) { if (!load || loading >= 8) { if (load) more = true; return null; } t = new Image(); tiles[k] = t; count++; loading++; t.onload = function () { loading--; t.ok = true; tilesNew = true; }; t.onerror = function () { loading--; t.bad = Date.now(); tilesNew = true; }; t.src = 'https://cyberjapandata.gsi.go.jp/xyz/pale/' + k + '.png'; }
      t.used = stamp; return t.ok ? t : null;
    }
    var more = false, tilesNew = false;
    function sweep() { if (count <= 200) return; Object.keys(tiles).filter(function (k) { return tiles[k].used < stamp && (tiles[k].ok || tiles[k].bad); }).sort(function (a, b) { return tiles[a].used - tiles[b].used; }).slice(0, count - 150).forEach(function (k) { delete tiles[k]; count--; }); }
    function dot(x, y, r, f, s, w) { g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.fillStyle = f; g.fill(); if (w) { g.lineWidth = w; g.strokeStyle = s; g.stroke(); } }
    function label(t, x, y, u) { g.font = 'bold ' + Math.round(u * 1.05) + 'px Arial, sans-serif'; g.lineJoin = 'round'; g.lineWidth = u * 0.32; g.strokeStyle = C.halo; g.strokeText(t, x, y); g.fillStyle = C.ink; g.fillText(t, x, y); }
    var U = 14;
    // lower canvas: map, line, stations, names. Only drawn again when the view or a tile changes
    function paint() {
      var u = U; g = gb; stamp++; more = false; g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.fillStyle = dark ? '#ffffff' : C.bg; g.fillRect(0, 0, W, H);
      var Z = Math.max(5, Math.min(18, Math.round(z))), n = Math.pow(2, Z), s = sc() / n, x0 = cx * n - W / 2 / s, y0 = cy * n - H / 2 / s, x, y, i, t, q, S = sc(), ox = W / 2 - cx * S, oy = H / 2 - cy * S;
      for (x = Math.floor(x0); x <= x0 + W / s; x++) for (y = Math.floor(y0); y <= y0 + H / s; y++) {
        if (x < 0 || y < 0 || x >= n || y >= n) continue; var X = (x - x0) * s, Y = (y - y0) * s; t = tile(Z, x, y, true); if (t) { g.drawImage(t, X, Y, s + 0.6, s + 0.6); continue; }
        for (i = 1; i < 4 && Z - i >= 5; i++) { var f = Math.pow(2, i), px_ = Math.floor(x / f), py_ = Math.floor(y / f); t = tile(Z - i, px_, py_, false); if (t) { g.drawImage(t, (x - px_ * f) * 256 / f, (y - py_ * f) * 256 / f, 256 / f, 256 / f, X, Y, s + 0.6, s + 0.6); break; } }
      }
      if (dark) {
        var M = modes(); if (M.difference && M.lighter) { g.globalCompositeOperation = 'difference'; g.fillStyle = '#ffffff'; g.fillRect(0, 0, W, H); if (M.color) { g.globalCompositeOperation = 'color'; g.fillStyle = '#5f86ad'; g.fillRect(0, 0, W, H); } g.globalCompositeOperation = 'lighter'; g.fillStyle = C.bg; g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'source-over'; g.fillStyle = 'rgba(8,14,20,0.25)'; g.fillRect(0, 0, W, H); }
        else { g.fillStyle = 'rgba(8,14,20,0.80)'; g.fillRect(0, 0, W, H); }
      }
      var L = LINE[Math.max(0, Math.min(LINE.length - 1, Math.floor((z - 5) / 2)))], on = false, ax = 0, ay = 0, bx, by, m = u; g.beginPath();
      for (i = 0; i < L.length; i += 2) { bx = L[i] * S + ox; by = L[i + 1] * S + oy; if (i) { if (Math.max(ax, bx) < -m || Math.min(ax, bx) > W + m || Math.max(ay, by) < -m || Math.min(ay, by) > H + m) on = false; else { if (!on) g.moveTo(ax, ay); g.lineTo(bx, by); on = true; } } ax = bx; ay = by; }
      g.lineJoin = 'round'; g.lineWidth = u * 0.5; g.strokeStyle = C.rim; g.stroke(); g.lineWidth = u * 0.25; g.strokeStyle = C.line; g.stroke();
      for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); if (q[0] < -99 || q[1] < -99 || q[0] > W + 99 || q[1] > H + 99) continue; var sl = station === i; dot(q[0], q[1], u * (sl ? 0.62 : 0.42), sl ? C.stR : C.st, sl ? C.st : C.stR, u * 0.16); }
      base = [cx, cy]; sweep();
    }
    // upper canvas: camera and trains, drawn again with every message of the module
    function paintLive() {
      var u = U; g = gt; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); if (latest) trains(u); names(u); }
    function trains(u) {
      var i, t, q;
      q = px(latest.cam[0], latest.cam[1]); var r = latest.r / 40075016.7 / Math.cos(latest.cam[0] * Math.PI / 180) * sc(); if (r < 6 * (W + H)) { g.beginPath(); g.arc(q[0], q[1], r, 0, 6.2832); g.fillStyle = C.area; g.fill(); g.lineWidth = u * 0.12; g.strokeStyle = C.grn; g.stroke(); } dot(q[0], q[1], u * 0.5, C.grn, C.halo, u * 0.18);
      for (i = 0; i < latest.t.length; i++) { t = latest.t[i]; q = px(t[3], t[4]); if (q[0] < -30 || q[1] < -30 || q[0] > W + 30 || q[1] > H + 30) continue; var o2 = key(t) === sel, rr = u * (o2 ? 0.75 : 0.5); g.save(); g.translate(q[0], q[1]); g.rotate(t[5] * Math.PI / 180); g.beginPath(); g.moveTo(0, -rr * 2); g.lineTo(rr * 0.75, -rr * 0.6); g.lineTo(-rr * 0.75, -rr * 0.6); g.fillStyle = C.col[t[0]]; g.fill(); g.restore(); dot(q[0], q[1], rr, C.col[t[0]], t[7] ? C.ink : C.halo, u * (t[7] ? 0.24 : 0.14)); }
    }
    function names(u) {
      var used = [], rank = [0, 16, 12, 21, 15, 2, 19, 7, 9, 17, 3, 14, 10, 5, 4, 1, 6, 18, 8, 11, 13, 20]; if (station >= 0) rank.unshift(station);
      rank.forEach(function (i) { var q = px(R.s[i][1], R.s[i][2]), w = R.s[i][0].length * u * 0.62, b = [q[0] + u * 0.8, q[1] - u * 1.9, w, u * 1.3]; if (q[0] < 0 || q[1] < 0 || q[0] > W || q[1] > H) return; if (b[0] + w > W) b[0] = q[0] - u * 0.8 - w; for (var k = 0; k < used.length; k++) { var c = used[k]; if (b[0] < c[0] + c[2] && c[0] < b[0] + b[2] && b[1] < c[1] + c[3] && c[1] < b[1] + b[3]) return; } used.push(b); label(name(i), b[0], q[1] - u * 0.8, u); });
    }
    var base = [0, 0];
    // the panel is described as a list; existing elements stay and only get the texts that changed
    var spec = [], rows = [];
    function text(cls, t, color) { spec.push({ k: cls, t: [t], c: color || '' }); }
    function put(e, i, v) { if (e.v[i] !== v) { e.v[i] = v; e.n[i].textContent = v; } }
    function show(top) {
      var i, e, q; for (i = 0; i < spec.length; i++) {
        q = spec[i]; e = rows[i];
        if (!e || e.k !== q.k) {
          var n = el('div', q.k === 'row' ? 'tkd-row' : q.k); e = { k: q.k, e: n, n: [n], v: [], c: '', f: null };
          if (q.k === 'row') { e.d = el('div', 'tkd-dot', null, n); var m = el('div', 'tkd-mid', null, n), a = el('div', 'tkd-big', '', m), b = el('div', 'tkd-small', '', m), r = el('div', 'tkd-right', null, n); e.n = [a, b, el('div', 'tkd-big', '', r), el('div', 'tkd-small', '', r)]; (function (e) { e.e.addEventListener('click', function () { if (e.f) e.f(); }); })(e); }
          if (rows[i]) { body.replaceChild(n, rows[i].e); } else body.appendChild(n); rows[i] = e;
        }
        q.t.forEach(function (v, j) { put(e, j, v); }); if (e.c !== q.c) { e.c = q.c; if (e.d) e.d.style.background = q.c; else e.e.style.color = q.c; }
        if (q.k === 'row' && !!q.f !== !!e.f) e.e.classList.toggle('tkd-tap', !!q.f); e.f = q.f || null;
      }
      while (rows.length > spec.length) body.removeChild(rows.pop().e); if (top !== null) body.scrollTop = top;
    }
    function row(p, color, big, small, right, rs, f) { spec.push({ k: 'row', t: [big, small, right, rs || ''], c: color, f: f || null }); }
    function where(t) { return t[9] >= 0 ? T.at + name(t[9]) : t[6] + ' km/h' + (t[10] >= 0 ? ', ' + name(t[10]) + ' ' + wait(t[11]) : '') + (t[8] ? ', ' + T.tun : ''); }
    function trainRow(t) { var d = km(latest.cam, [t[3], t[4]]); row(body, C.col[t[0]], TYPE[t[1]] + ' ' + T.to + name(t[12]), where(t), (d < 10 ? d.toFixed(1) : Math.round(d)) + ' km', t[7] ? T.shown : '', function () { pickTrain(t, true); }); }
    function panel(force) {
      var s = view + station + sel + lang + dark; spec = []; build(); show(force && s !== sig ? 0 : null); sig = s;
    }
    function build() {
      if (view === 'stations') { R.s.forEach(function (s, i) { row(body, C.ink, name(i), T.board, latest ? Math.round(km(latest.cam, [s[1], s[2]])) + ' km' : '', '', function () { pickStation(i, true); }); }); return; }
      if (view === 'station') {
        text('tkd-h1', name(station)); text('tkd-sub', T.board + (clock(0) ? ' \u00b7 ' + T.local + ' ' + clock(0) : '')); if (!latest || latest.s !== station) return;
        [0, 1].forEach(function (d) { var L = latest.b.filter(function (x) { return x[0] === d && !x[5] && !x[6]; }), E = latest.b.filter(function (x) { return x[0] === d && !x[5] && x[6]; }), P = latest.b.filter(function (x) { return x[0] === d && x[5]; }); if (!L.length && !E.length) return; text('tkd-h2', d ? T.toT : T.toO, C.col[d]);
          L.concat(E).slice(0, 5).forEach(function (x) { var at = x[3] <= 0; row(body, C.tcol[x[1]], TYPE[x[1]] + ' ' + T.to + name(x[2]), x[6] ? T.term : at ? T.stand : T.arr + ' ' + clock(x[3]), x[6] ? wait(x[3]) : at ? T.dep + ' ' + wait(x[4]) : wait(x[3]), x[6] ? '' : T.dep + ' ' + clock(x[4])); });
          if (P.length) text('tkd-pass', TYPE[P[0][1]] + ' ' + T.pass + ', ' + wait(Math.max(0, P[0][3]))); });
        return;
      }
      if (!latest) { text('tkd-empty', T.pick); return; }
      if (view === 'train') { var t = train(); if (t) { text('tkd-h1', TYPE[t[1]] + ' ' + T.to + name(t[12]), C.col[t[0]]); text('tkd-sub', where(t) + (t[7] ? ' \u00b7 ' + T.shown : '')); } else { sel = null; follow = false; view = 'trains'; upd(); } }
      text('tkd-h2', T.near); sorted().slice(0, 14).forEach(trainRow);
    }
    function upd() { ttl.textContent = T.app; bF.textContent = T.fol; bC.textContent = T.cam; bA.textContent = T.all; bT.textContent = T.trains; bS.textContent = T.stations; bL.textContent = T.lang; bN.textContent = T[mode]; att.textContent = T.attr.replace(' \u00b7', (dark ? T.edit : '') + ' \u00b7'); live = true; bF.classList.toggle('on', follow); bT.classList.toggle('on', view === 'trains' || view === 'train'); bS.classList.toggle('on', view === 'stations' || view === 'station'); }
    function size() { var w = root.clientWidth, h = root.clientHeight; if (!w || !h) return; root.classList.toggle('tkd-wide', w > h * 1.1); root.style.fontSize = Math.max(11, Math.min(w, h) / (w > h * 1.1 ? 52 : 46)).toFixed(1) + 'px'; var a = map.clientWidth, b = map.clientHeight; if (a !== W || b !== H) { W = a; H = b; cb.width = cv.width = a; cb.height = cv.height = b; U = Math.max(11, Math.min(w, h) / 48); dirty = true; if (!fitted) { fitted = true; fit(); } } }
    function pos(e) { var r = map.getBoundingClientRect(); return [(e.clientX - r.left) * (r.width ? W / r.width : 1), (e.clientY - r.top) * (r.height ? H / r.height : 1)]; }
    function tap(p) { var b = null, m = U * 1.7, i, q, d; if (latest) for (i = 0; i < latest.t.length; i++) { q = px(latest.t[i][3], latest.t[i][4]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < m) { m = d; b = latest.t[i]; } } var c = -1, mc = U * 2; for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < mc) { mc = d; c = i; } } if (c >= 0 && (!b || mc <= m + U * 0.6)) pickStation(c, false); else if (b) pickTrain(b, false); upd(); }
    cv.addEventListener('mousedown', function (e) { var p = pos(e); drag = [p[0], p[1], cx, cy, false]; });
    function move(e) { if (!drag) return; if (e.buttons === 0) { drag = null; return; } var p = pos(e), x = p[0] - drag[0], y = p[1] - drag[1]; if (!drag[4] && Math.abs(x) + Math.abs(y) > U * 0.5) { drag[4] = true; follow = false; upd(); } if (drag[4]) { cx = drag[2] - x / sc(); cy = drag[3] - y / sc(); pan = true; } }
    function up(e) { var d = drag; drag = null; if (pan) dirty = true; if (d && !d[4] && e.target === cv) tap(pos(e)); }
    window.addEventListener('mousemove', move); window.addEventListener('mouseup', up);
    cv.addEventListener('wheel', function (e) { e.preventDefault(); var p = pos(e); zoom(e.deltaY < 0 ? 0.5 : -0.5, p[0], p[1]); });
    upd(); var sized = 0;
    this.frame = function () {
      if (!open) return; var n = Date.now(); if (n - sized > 300) { sized = n; size(); theme(false); var ok = latest && n - latestAt < 5000, st = ok ? T.live : latest ? T.lost : T.wait; if (stat.textContent !== st) stat.textContent = st; stat.classList.toggle('bad', !ok); }
      if (latestAt !== seen) { seen = latestAt; var t = train(); if (follow && t && !drag) { var a = mx(t[4]), b = my(t[3]); if ((Math.abs(a - base[0]) + Math.abs(b - base[1])) * sc() > 1) { cx = a; cy = b; dirty = true; } } panel(false); live = true; }
      if (!W) return;
      if (tilesNew && n - painted > 150) { tilesNew = false; dirty = true; }
      if (pan && !dirty) { if (n - painted > 140) dirty = true; else { var s = sc(); lay.style.transform = 'translate(' + ((base[0] - cx) * s).toFixed(1) + 'px,' + ((base[1] - cy) * s).toFixed(1) + 'px)'; shifted = true; pan = false; late = true; } }
      if (late && !pan && !dirty && n - painted > 140) dirty = true;
      if (dirty) { dirty = pan = late = false; painted = n; paint(); live = true; if (shifted) { shifted = false; lay.style.transform = 'none'; } }
      if (live && !late) { live = false; paintLive(); }
    }; var shifted = false, late = false;
    this.close = function () { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); station = -1; };
    theme(true); upd(); panel(true); self.pickStation = pickStation; self.pickTrain = pickTrain;
  }
  if (typeof window !== 'undefined') window.__tkdKarte = undefined;
  if (typeof window === 'undefined' || !window.EFB_API || typeof msfssdk === 'undefined') return;

  // ------------------------------------------------------------ frame that the EFB expects around the app
  var F = msfssdk.FSComponent;
  class ShinkansenMapView extends msfssdk.DisplayComponent {
    constructor(props) { super(props); this.root = F.createRef(); this.map = null; }
    render() { return F.buildComponent('div', { ref: this.root, class: 'tkd' }); }
    onAfterRender() { connect(); this.map = new Karte(this.root.instance); this.start(); }
    start() { open = true; ping(); if (!pingTimer) pingTimer = setInterval(ping, 2000); }
    stop() { open = false; if (pingTimer) { clearInterval(pingTimer); pingTimer = null; } }
    onUpdate() { if (this.map) this.map.frame(); }
    onOpen() { this.start(); }
    onResume() { this.start(); }
    onPause() { this.stop(); }
    onClose() { this.stop(); }
    routeGamepadInteractionEvent() { }
    handlePageKeyAction() { }
    destroy() { this.stop(); if (this.map) this.map.close(); this.map = null; if (super.destroy) super.destroy(); }
  }
  class ShinkansenMap {
    constructor() { this.available = msfssdk.Subject.create(true); this.BootMode = 0; this.SuspendMode = 0; this.options = {}; this._fav = -1; this._done = false; this._ready = false; }
    get internalName() { return ID; }
    get name() { return 'Shinkansen Map'; }
    get icon() { return ROOT + 'Assets/app-icon.svg'; }
    get compatibleAircraftModels() { return undefined; }
    get isReady() { return this._ready; }
    get favoriteIndex() { return this._fav; }
    set favoriteIndex(i) { this._fav = i; }
    get unitsSettingsManager() { return this._p.unitsSettingManager; }
    get efbSettingsManager() { return this._p.efbSettingsManager; }
    get notificationManager() { return this._p.notificationManager; }
    get onboardingManager() { return this._p.onboardingManager; }
    getVersion() { return VERSION; }
    getIsSearchable() { return true; }
    getIsFavoritable() { return true; }
    install() {
      var css = window.EFB_API.loadCss(ROOT + ID + '.css').catch(function (e) { console.warn('ShinkansenMap: style sheet', e); });
      var js = typeof RegisterCommBusListener === 'function' ? Promise.resolve() : window.EFB_API.loadJs('coui://html_ui/JS/Services/CommBus.js').catch(function (e) { console.warn('ShinkansenMap: CommBus.js', e); });
      return Promise.all([css, js]);
    }
    _install(p) {
      if (this._done) return Promise.reject('App already installed.'); this._done = true; this._p = p; this.bus = p.bus; this._fav = p.favoriteIndex === undefined ? -1 : p.favoriteIndex; this.options = p.options || {}; var s = this;
      return this.install(p).then(function () { s._ready = true; Coherent.trigger('EFB_APP_INSTALLED', s.name, s.internalName, '1.0.3', VERSION); });
    }
    render() { return F.buildComponent(ShinkansenMapView, { bus: this.bus }); }
  }
  window.EFB_API.use(ShinkansenMap);
})();
