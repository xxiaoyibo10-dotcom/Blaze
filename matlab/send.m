clear;
clc;
% delete(serialport);
% global obj3;
global ErrFlag;
% global Time;
% global ChaserJ2000PosX ChaserJ2000PosY ChaserJ2000PosZ;
% global ChaserJ2000VelX ChaserJ2000VelY ChaserJ2000VelZ;
% global TargetJ2000PosX TargetJ2000PosY TargetJ2000PosZ;
% global TargetJ2000VelX TargetJ2000VelY TargetJ2000VelZ;
% global ChaserQ;
% global J2000SunVectorX J2000SunVectorY J2000SunVectorZ;
% global J2000MoomVectorX J2000MoomVectorY J2000MoomVectorZ;
% global Quat_bi;

obj3 = instrfind('Type', 'serial', 'Port', 'COM5', 'Tag', ''); 
if isempty(obj3)
    obj3 = serial('COM5');
else
    fclose(obj3);
    obj3 = obj3(1);
end
fopen(obj3);
set(obj3, 'BaudRate', 115200);
set(obj3, 'Timeout', 3600.0);

scriptDir = fileparts(mfilename('fullpath'));
excelPath = fullfile(scriptDir, '..', 'telemetry_data', ...
    '小光电模拟器通讯数据0520.xlsx');
A = readmatrix(excelPath, 'Range', 'A2:W18322');
step = 1;
firstExcelRow = 15603;
lastExcelRow = 15802;
i  = firstExcelRow - 1;
lastRow = lastExcelRow - 1;
ErrFlag = 0;

while i <= lastRow
% for i = 1:step:18321
if ErrFlag == 0
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%
    tTime_hex = num2hex(single(A(i,1)));
    
    Chaser_J2000_PosX_hex = num2hex(double(A(i,2)));
    Chaser_J2000_PosY_hex = num2hex(double(A(i,3)));
    Chaser_J2000_PosZ_hex = num2hex(double(A(i,4)));

    Chaser_J2000_VelX_hex = num2hex(single(A(i,5)));
    Chaser_J2000_VelY_hex = num2hex(single(A(i,6)));
    Chaser_J2000_VelZ_hex = num2hex(single(A(i,7)));
    
    %%%对N位二进制表示的有符号十进制数，其数值范围为-2^(N-1)~2^(N-1)-1，对正数n，对应十六进制数为dec2hex(n)；对负数n，对应十六进制数为dec2hex(2^N+n)。
    Target_J2000_PosX_hex = num2hex(double(A(i,8)));
    Target_J2000_PosY_hex = num2hex(double(A(i,9)));
    Target_J2000_PosZ_hex = num2hex(double(A(i,10)));

    Target_J2000_VelX_hex = num2hex(single(A(i,11)));
    Target_J2000_VelY_hex = num2hex(single(A(i,12)));
    Target_J2000_VelZ_hex = num2hex(single(A(i,13)));
    
    Q0_hex = num2hex(single(A(i,14)));
    Q1_hex = num2hex(single(A(i,15)));
    Q2_hex = num2hex(single(A(i,16)));
    Q3_hex = num2hex(single(A(i,17)));
    
    Vector_sun_X_hex = num2hex(single(A(i,18)));
    Vector_sun_Y_hex = num2hex(single(A(i,19)));
    Vector_sun_Z_hex = num2hex(single(A(i,20)));
    
    Vector_moon_X_hex = num2hex(single(A(i,21)));
    Vector_moon_Y_hex = num2hex(single(A(i,22)));
    Vector_moon_Z_hex = num2hex(single(A(i,23)));
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    send1_1 = hex2dec('53');
    send1_2 = hex2dec('44');
    send1 = [send1_1 send1_2];
    
    send2_1 = hex2dec(tTime_hex(1:2));
    send2_2 = hex2dec(tTime_hex(3:4));
    send2_3 = hex2dec(tTime_hex(5:6));
    send2_4 = hex2dec(tTime_hex(7:8));
    send2 = [send2_1 send2_2 send2_3 send2_4];
    
    send3_1 = hex2dec(Chaser_J2000_PosX_hex(1:2));
    send3_2 = hex2dec(Chaser_J2000_PosX_hex(3:4));
    send3_3 = hex2dec(Chaser_J2000_PosX_hex(5:6));
    send3_4 = hex2dec(Chaser_J2000_PosX_hex(7:8));
    send3_5 = hex2dec(Chaser_J2000_PosX_hex(9:10));
    send3_6 = hex2dec(Chaser_J2000_PosX_hex(11:12));
    send3_7 = hex2dec(Chaser_J2000_PosX_hex(13:14));
    send3_8 = hex2dec(Chaser_J2000_PosX_hex(15:16));
    send3 = [send3_1 send3_2 send3_3 send3_4 send3_5 send3_6 send3_7 send3_8];
    
    send4_1 = hex2dec(Chaser_J2000_PosY_hex(1:2));
    send4_2 = hex2dec(Chaser_J2000_PosY_hex(3:4));
    send4_3 = hex2dec(Chaser_J2000_PosY_hex(5:6));
    send4_4 = hex2dec(Chaser_J2000_PosY_hex(7:8));
    send4_5 = hex2dec(Chaser_J2000_PosY_hex(9:10));
    send4_6 = hex2dec(Chaser_J2000_PosY_hex(11:12));
    send4_7 = hex2dec(Chaser_J2000_PosY_hex(13:14));
    send4_8 = hex2dec(Chaser_J2000_PosY_hex(15:16));
    send4 = [send4_1 send4_2 send4_3 send4_4 send4_5 send4_6 send4_7 send4_8];
    
    send5_1 = hex2dec(Chaser_J2000_PosZ_hex(1:2));
    send5_2 = hex2dec(Chaser_J2000_PosZ_hex(3:4));
    send5_3 = hex2dec(Chaser_J2000_PosZ_hex(5:6));
    send5_4 = hex2dec(Chaser_J2000_PosZ_hex(7:8));
    send5_5 = hex2dec(Chaser_J2000_PosZ_hex(9:10));
    send5_6 = hex2dec(Chaser_J2000_PosZ_hex(11:12));
    send5_7 = hex2dec(Chaser_J2000_PosZ_hex(13:14));
    send5_8 = hex2dec(Chaser_J2000_PosZ_hex(15:16));
    send5 = [send5_1 send5_2 send5_3 send5_4 send5_5 send5_6 send5_7 send5_8];
    
    send6_1 = hex2dec(Chaser_J2000_VelX_hex(1:2));
    send6_2 = hex2dec(Chaser_J2000_VelX_hex(3:4));
    send6_3 = hex2dec(Chaser_J2000_VelX_hex(5:6));
    send6_4 = hex2dec(Chaser_J2000_VelX_hex(7:8));
    send6 = [send6_1 send6_2 send6_3 send6_4];
    
    send7_1 = hex2dec(Chaser_J2000_VelY_hex(1:2));
    send7_2 = hex2dec(Chaser_J2000_VelY_hex(3:4));
    send7_3 = hex2dec(Chaser_J2000_VelY_hex(5:6));
    send7_4 = hex2dec(Chaser_J2000_VelY_hex(7:8));
    send7 = [send7_1 send7_2 send7_3 send7_4];
    
    send8_1 = hex2dec(Chaser_J2000_VelZ_hex(1:2));
    send8_2 = hex2dec(Chaser_J2000_VelZ_hex(3:4));
    send8_3 = hex2dec(Chaser_J2000_VelZ_hex(5:6));
    send8_4 = hex2dec(Chaser_J2000_VelZ_hex(7:8));
    send8 = [send8_1 send8_2 send8_3 send8_4];
    
    send9_1 = hex2dec(Target_J2000_PosX_hex(1:2));
    send9_2 = hex2dec(Target_J2000_PosX_hex(3:4));
    send9_3 = hex2dec(Target_J2000_PosX_hex(5:6));
    send9_4 = hex2dec(Target_J2000_PosX_hex(7:8));
    send9_5 = hex2dec(Target_J2000_PosX_hex(9:10));
    send9_6 = hex2dec(Target_J2000_PosX_hex(11:12));
    send9_7 = hex2dec(Target_J2000_PosX_hex(13:14));
    send9_8 = hex2dec(Target_J2000_PosX_hex(15:16));
    send9 = [send9_1 send9_2 send9_3 send9_4 send9_5 send9_6 send9_7 send9_8];
    
    send10_1 = hex2dec(Target_J2000_PosY_hex(1:2));
    send10_2 = hex2dec(Target_J2000_PosY_hex(3:4));
    send10_3 = hex2dec(Target_J2000_PosY_hex(5:6));
    send10_4 = hex2dec(Target_J2000_PosY_hex(7:8));
    send10_5 = hex2dec(Target_J2000_PosY_hex(9:10));
    send10_6 = hex2dec(Target_J2000_PosY_hex(11:12));
    send10_7 = hex2dec(Target_J2000_PosY_hex(13:14));
    send10_8 = hex2dec(Target_J2000_PosY_hex(15:16));
    send10 = [send10_1 send10_2 send10_3 send10_4 send10_5 send10_6 send10_7 send10_8];
    
    send11_1 = hex2dec(Target_J2000_PosZ_hex(1:2));
    send11_2 = hex2dec(Target_J2000_PosZ_hex(3:4));
    send11_3 = hex2dec(Target_J2000_PosZ_hex(5:6));
    send11_4 = hex2dec(Target_J2000_PosZ_hex(7:8));
    send11_5 = hex2dec(Target_J2000_PosZ_hex(9:10));
    send11_6 = hex2dec(Target_J2000_PosZ_hex(11:12));
    send11_7 = hex2dec(Target_J2000_PosZ_hex(13:14));
    send11_8 = hex2dec(Target_J2000_PosZ_hex(15:16));
    send11 = [send11_1 send11_2 send11_3 send11_4 send11_5 send11_6 send11_7 send11_8];
    
    send12_1 = hex2dec(Target_J2000_VelX_hex(1:2));
    send12_2 = hex2dec(Target_J2000_VelX_hex(3:4));
    send12_3 = hex2dec(Target_J2000_VelX_hex(5:6));
    send12_4 = hex2dec(Target_J2000_VelX_hex(7:8));
    send12 = [send12_1 send12_2 send12_3 send12_4];
    
    send13_1 = hex2dec(Target_J2000_VelY_hex(1:2));
    send13_2 = hex2dec(Target_J2000_VelY_hex(3:4));
    send13_3 = hex2dec(Target_J2000_VelY_hex(5:6));
    send13_4 = hex2dec(Target_J2000_VelY_hex(7:8));
    send13 = [send13_1 send13_2 send13_3 send13_4];
    
    send14_1 = hex2dec(Target_J2000_VelZ_hex(1:2));
    send14_2 = hex2dec(Target_J2000_VelZ_hex(3:4));
    send14_3 = hex2dec(Target_J2000_VelZ_hex(5:6));
    send14_4 = hex2dec(Target_J2000_VelZ_hex(7:8));
    send14 = [send14_1 send14_2 send14_3 send14_4];
    
    send15_1 = hex2dec(Q0_hex(1:2));
    send15_2 = hex2dec(Q0_hex(3:4));
    send15_3 = hex2dec(Q0_hex(5:6));
    send15_4 = hex2dec(Q0_hex(7:8));
    send15 = [send15_1 send15_2 send15_3 send15_4];
    
    send16_1 = hex2dec(Q1_hex(1:2));
    send16_2 = hex2dec(Q1_hex(3:4));
    send16_3 = hex2dec(Q1_hex(5:6));
    send16_4 = hex2dec(Q1_hex(7:8));
    send16 = [send16_1 send16_2 send16_3 send16_4];
    
    send17_1 = hex2dec(Q2_hex(1:2));
    send17_2 = hex2dec(Q2_hex(3:4));
    send17_3 = hex2dec(Q2_hex(5:6));
    send17_4 = hex2dec(Q2_hex(7:8));
    send17 = [send17_1 send17_2 send17_3 send17_4];
    
    send18_1 = hex2dec(Q3_hex(1:2));
    send18_2 = hex2dec(Q3_hex(3:4));
    send18_3 = hex2dec(Q3_hex(5:6));
    send18_4 = hex2dec(Q3_hex(7:8));
    send18 = [send18_1 send18_2 send18_3 send18_4];
    
    send19_1 = hex2dec(Vector_sun_X_hex(1:2));
    send19_2 = hex2dec(Vector_sun_X_hex(3:4));
    send19_3 = hex2dec(Vector_sun_X_hex(5:6));
    send19_4 = hex2dec(Vector_sun_X_hex(7:8));
    send19 = [send19_1 send19_2 send19_3 send19_4];
    
    send20_1 = hex2dec(Vector_sun_Y_hex(1:2));
    send20_2 = hex2dec(Vector_sun_Y_hex(3:4));
    send20_3 = hex2dec(Vector_sun_Y_hex(5:6));
    send20_4 = hex2dec(Vector_sun_Y_hex(7:8));
    send20 = [send20_1 send20_2 send20_3 send20_4];
    
    send21_1 = hex2dec(Vector_sun_Z_hex(1:2));
    send21_2 = hex2dec(Vector_sun_Z_hex(3:4));
    send21_3 = hex2dec(Vector_sun_Z_hex(5:6));
    send21_4 = hex2dec(Vector_sun_Z_hex(7:8));
    send21 = [send21_1 send21_2 send21_3 send21_4];
    
    send22_1 = hex2dec(Vector_moon_X_hex(1:2));
    send22_2 = hex2dec(Vector_moon_X_hex(3:4));
    send22_3 = hex2dec(Vector_moon_X_hex(5:6));
    send22_4 = hex2dec(Vector_moon_X_hex(7:8)); 
    send22 = [send22_1 send22_2 send22_3 send22_4];
    
    send23_1 = hex2dec(Vector_moon_Y_hex(1:2));
    send23_2 = hex2dec(Vector_moon_Y_hex(3:4));
    send23_3 = hex2dec(Vector_moon_Y_hex(5:6));
    send23_4 = hex2dec(Vector_moon_Y_hex(7:8));
    send23 = [send23_1 send23_2 send23_3 send23_4];
    
    send24_1 = hex2dec(Vector_moon_Z_hex(1:2));
    send24_2 = hex2dec(Vector_moon_Z_hex(3:4));
    send24_3 = hex2dec(Vector_moon_Z_hex(5:6));
    send24_4 = hex2dec(Vector_moon_Z_hex(7:8));
    send24 = [send24_1 send24_2 send24_3 send24_4];
    
    send25 = hex2dec('AA');
    
    dec_FrameA = [send1 send2 send3 send4 send5 send6 send7 send8 send9 send10 send11 ...
        send12 send13 send14 send15 send16 send17 send18 send19 send20 send21 send22 send23 send24 send25];
    hex_FrameA = dec2hex(dec_FrameA);
    
    fwrite(obj3, dec_FrameA);
    disp(['第',num2str(i + 1),'行数据发送完成']);
    pause(0.05);
end
i = i + 1;

% disp(dec_FrameA)
end

fclose(obj3);
delete(obj3);
