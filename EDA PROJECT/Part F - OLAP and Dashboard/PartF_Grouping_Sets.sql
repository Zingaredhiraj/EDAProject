PS C:\Users\Admin\Downloads\EDA final Project> docker exec clickhouse clickhouse-client --query "SELECT                    
>>     multiIf(  
>>         StateRegionGroup = '' AND Rndrng_Prvdr_State_Abrvtn = '', 'Grand Total',
>>         StateRegionGroup = '', 'State Subtotal',
>>         Rndrng_Prvdr_State_Abrvtn = '', 'Region Subtotal',
>>         'Region + State'
>>     ) AS Aggregation_Level,
>>     StateRegionGroup,
>>     Rndrng_Prvdr_State_Abrvtn AS State,
>>     sum(ifNull(Tot_Dschrgs, 0)) AS Total_Discharges,
>>     count() AS Record_Count
>> FROM realtime_dw.medicare_events
>> GROUP BY GROUPING SETS (
>>     (StateRegionGroup, Rndrng_Prvdr_State_Abrvtn),
>>     (StateRegionGroup),
>>     (Rndrng_Prvdr_State_Abrvtn),
>>     ()
>> )
>> ORDER BY Aggregation_Level, StateRegionGroup, State"
Grand Total                     3432535 100000
Region + State  Midwest IA      30355   983
Region + State  Midwest IL      154493  4452
Region + State  Midwest IN      72311   2177
Region + State  Midwest KS      37536   1076
Region + State  Midwest MI      94405   2905
Region + State  Midwest MN      50111   1533
Region + State  Midwest MO      72531   2295
Region + State  Midwest ND      13130   372
Region + State  Midwest NE      24049   711
Region + State  Midwest OH      125170  3828
Region + State  Midwest SD      13509   409
Region + State  Midwest WI      42504   1522
Region + State  Northeast       CT      40995   1089
Region + State  Northeast       MA      121195  3013
Region + State  Northeast       ME      9057    314
Region + State  Northeast       NH      17421   582
Region + State  Northeast       NJ      115919  3167
Region + State  Northeast       NY      240659  5802
Region + State  Northeast       PA      153895  4677
Region + State  Northeast       RI      10610   322
Region + State  Northeast       VT      5908    207
Region + State  South   AL      49240   1623
Region + State  South   AR      41112   1215
Region + State  South   DC      11871   335
Region + State  South   DE      17883   364
Region + State  South   FL      317216  8437
Region + State  South   GA      87615   2820
Region + State  South   KY      52424   1525
Region + State  South   LA      42102   1400
Region + State  South   MD      86030   2393
Region + State  South   MS      40234   1144
Region + State  South   NC      112099  3193
Region + State  South   OK      48296   1435
Region + State  South   SC      60207   1858
Region + State  South   TN      82719   2427
Region + State  South   TX      232269  6818
Region + State  South   VA      98592   2855
Region + State  South   WV      26962   800
Region + State  West    AK      6168    225
Region + State  West    AZ      62049   1953
Region + State  West    CA      303827  8766
Region + State  West    CO      30669   1107
Region + State  West    HI      8591    246
Region + State  West    ID      12301   420
Region + State  West    MT      11287   426
Region + State  West    NM      11056   403
Region + State  West    NV      29231   893
Region + State  West    OR      25104   903
Region + State  West    UT      17959   575
Region + State  West    WA      57674   1850
Region + State  West    WY      3985    155
Region Subtotal Midwest         730104  22263
Region Subtotal Northeast               715659  19173
Region Subtotal South           1406871 40642
Region Subtotal West            579901  17922
State Subtotal          AK      6168    225
State Subtotal          AL      49240   1623
State Subtotal          AR      41112   1215
State Subtotal          AZ      62049   1953
State Subtotal          CA      303827  8766
State Subtotal          CO      30669   1107
State Subtotal          CT      40995   1089
State Subtotal          DC      11871   335
State Subtotal          DE      17883   364
State Subtotal          FL      317216  8437
State Subtotal          GA      87615   2820
State Subtotal          HI      8591    246
State Subtotal          IA      30355   983
State Subtotal          ID      12301   420
State Subtotal          IL      154493  4452
State Subtotal          IN      72311   2177
State Subtotal          KS      37536   1076
State Subtotal          KY      52424   1525
State Subtotal          LA      42102   1400
State Subtotal          MA      121195  3013
State Subtotal          MD      86030   2393
State Subtotal          ME      9057    314
State Subtotal          MI      94405   2905
State Subtotal          MN      50111   1533
State Subtotal          MO      72531   2295
State Subtotal          MS      40234   1144
State Subtotal          MT      11287   426
State Subtotal          NC      112099  3193
State Subtotal          ND      13130   372
State Subtotal          NE      24049   711
State Subtotal          NH      17421   582
State Subtotal          NJ      115919  3167
State Subtotal          NM      11056   403
State Subtotal          NV      29231   893
State Subtotal          NY      240659  5802
State Subtotal          OH      125170  3828
State Subtotal          OK      48296   1435
State Subtotal          OR      25104   903
State Subtotal          PA      153895  4677
State Subtotal          RI      10610   322
State Subtotal          SC      60207   1858
State Subtotal          SD      13509   409
State Subtotal          TN      82719   2427
State Subtotal          TX      232269  6818
State Subtotal          UT      17959   575
State Subtotal          VA      98592   2855
State Subtotal          VT      5908    207
State Subtotal          WA      57674   1850
State Subtotal          WI      42504   1522
State Subtotal          WV      26962   800
State Subtotal          WY      3985    155