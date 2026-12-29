static void cases(void) {
    {
        Check gate_data={.field=&fake_field};
        permitted=1;bits=32;disk_mask=0;
        TEST(check_fly(&gate_data)==1);
        disk_mask=255;badge_mask=65535;failed=0;low_memory=1;
        void *mon=hm_actor(&fake_field,1);
        TEST(!mon);
        hm_release(mon);
        low_memory=0;
        const unsigned needed[]={32,2,1};
        for(unsigned i=0;i<3;i++){
            slots[i][1]=slots[i][0]-needed[i]+1;
            TEST(!hm_banner_ready());
            slots[i][1]--;
            TEST(hm_banner_ready());
        }
        for(unsigned i=0;i<3;i++)slots[i][1]=0;
    }

    Msg msg={.type=1,.file=211};
    Task task={.field=&fake_field,.owned=&map_system};
    fake_field=(Field){ .avatar=&avatar, .save=&fake_save, .task=&task,
                        .map_system=&map_system,.location=&map };
    Check water={.field=&fake_field};
    bits=32; badge_mask=65535; disk_mask=255; permitted=1; state=2;
    for(direction=0;direction<4;direction++){
        bits=32;TEST(check_waterfall(&water)==(direction>1));
        bits=0;TEST(!check_waterfall(&water));
    }
    direction=0;
    for(unsigned h=0;h<8;h++){
        if(h==1)continue;
        selected=h;
        for(unsigned n=0;n<16;n++){
            disk_mask=n&1?255u:255u^(1u<<h);
            badge_mask=n&2?65535u:65535u^(1u<<badge[h]);
            bits=n&4?32:0;
            permitted=n&8;
            Check d;
            init(&fake_field,&d);
            TEST(!hm_check(&d,h)==(bits?n==15:!!permitted));
            status=4;
            TEST(hm_check(&d,h)==4);
            status=0;
        }
        for(unsigned n=0;n<87;n++){
            Ctx ctx={.table=commands,.pc=script+120,.base=script,
                     .manager=&task,.field=&fake_field,.msg=&msg};
            Route route={.hm=h,.stop=150,.resume=180,.start=118,.result=15};
            disk_mask=255;badge_mask=65535;bits=32;permitted=1;
            int rock=(h==0 || h==5 || h==3);
            int unlock=(n&1) && (h==2 || h==4 || h==6);
            script[180]=unlock?0x62:0x61;
            script[174]=255;
            object=n==70?&alternate:&target;
            last=target.id=27;
            room=n==76?12000:131072;
            slots[0][1]=n==77?64:(n==82 || n==83)?32:0;
            slots[1][1]=n==78?15:0;
            slots[2][1]=n==79?8:0;
            queues[0]=n==80?NULL:slots[0];
            hidden=chosen=shown=unlocked_actor=0;
            already_hidden=n==84;
            map=42;
            fake_field.map_system=&map_system;
            state=h==6?2:0;direction=n==74?2:n==75?3:n==85?1:0;
            low_memory=n==18;
            failed=n==1;
            start_failed=n==2;
            result=n==3;
            appeared=0;effect=0;bonus=19;
            names=move_names=close_count=starts=destroys=transfer=0;
            revoke_on_delete=n==15;
            withdrawn=(n==16 && h==3);
            recalls=fx=bgm=0;
            unsigned before=created;
            int running=begin(&ctx,&route);
            for(unsigned frame=0;running && frame<12;frame++){
                TEST(ctx.mode==2 && ctx.native);
                if(frame==1 && n==4)object=&alternate;
                if(frame==1 && n==17)failed=1;
                if(frame==4 && n==81)room=12000;
                if(frame==4 && n==82)slots[0][1]++; /* 32 -> 31 available. */
                if(frame==6){
                    if(n==71)target.id++;
                    if(n==72)last++;
                    if(n==73)last=++target.id;
                }
                if(frame==6){
                    if(n==5) map++;
                    if(n==6) x++;
                    if(n==7) z++;
                    if(n==8) direction++;
                    if(n==9) state++;
                    if(n==10) fake_field.map_system=&other_map;
                    if(n==11) disk_mask=0;
                    if(n==12) badge_mask=0;
                    if(n==13) bits=0;
                    if(n==14) permitted=0;
                }
                if(frame==7){disk_mask=badge_mask=65535;bits=32;permitted=1;}
                if(frame==8)appeared=1;
                running=!ctx.native(&ctx);
            }
            TEST(task.owned==&map_system);
            if(transfer)release_motion(&task);
            TEST(ctx.native==NULL);
            int ok=n==0 || (n>=19 && n<70) || (n==16 && h!=3) ||
                (n>=70 && n<=73 && !rock) || ((n==74 || n==75) && h!=6) || n>=83;
            TEST(hidden==shown && shown==chosen);
            TEST(!ok || shown==1);
            TEST(unlocked_actor==(unlock&&ok));
            TEST(n<76 || n>82 || !starts);
            TEST(n!=70 || !rock || !names);
            TEST(!running && ctx.data[3]==0 && !held);
            TEST(ctx.pc==script+(ok?180:150));
            TEST(!ok || (names==1 && move_names==1 && close_count==1));
            TEST(allocations==freed && starts==destroys && starts<=1);
            TEST(n!=3 || before==created);
            TEST(effect==(ok && h==3));
            TEST(bonus==(ok && h==5?0:19));
            TEST(transfer==(ok && (h==2 || h==4 || h==6 || h==7)));
        }
    }
}
static void ice_path(void){
    bits=32;disk_mask=255;badge_mask=65535;failed=low_memory=withdrawn=0;
    permitted=1;map=238;direction=1;selected=3;state=0;
    Msg msg={.type=1,.file=211};
    Task task={.field=&fake_field};
    fake_field=(Field){ .avatar=&avatar, .save=&fake_save, .task=&task,
                        .map_system=&map_system,.location=&map };
    hidden=chosen=shown=0;
    for(unsigned n=0;n<6;n++){
        Ctx ctx={.table=commands,.pc=script+120,.base=script,
                 .manager=&task,.field=&fake_field,.msg=&msg};
        Route route={.hm=3,.stop=150,.resume=180,.start=(n==1?0x648:0x51c),.result=15};
        fake_field.load_type=(n==2 || n==3)?n:0;
        permitted=n!=4;
        withdrawn=n==5;
        int ret=begin(&ctx,&route);
        TEST(ret==(n==0));
        if(ret){
            result=1;
            for(unsigned frame=0;frame<6&&ctx.data[3];frame++)ctx.native(&ctx);
            TEST(!ctx.data[3]);
        }
        TEST(allocations==freed);
    }
}
static void dispatch_cases(void){
    hidden=chosen=shown=0;
    for(unsigned h=2;h<=6;h+=4){
        for(unsigned n=0;n<64;n++){
            learned=n&1;bits=n&2?32:0;surface=n&4;
            badge_mask=n&8?65535u:65535u^(1u<<badge[h]);
            disk_mask=n&16?255u:255u^(1u<<h);
            state=n&32?2:0;
            searched=0;
            int enabled=gate(&fake_field,moves[h],&fake_field,1);
            int want=bits?((n&24)==24 && (h==2 || surface)):!!learned;
            TEST(enabled==(want && (h==2 || state==2)));
            TEST(searched==(!bits && (h==2 || state==2)?1u:0u));
            if(h==6)for(unsigned dir=0;dir<4;dir++)if(dir!=1)
                TEST(!gate(&fake_field,127,&fake_field,dir));
        }
    }
    script[0]=0x4a;script[4]=0x79;script[8]=0xea;
    Msg msg={.type=1,.file=211};
    Task task={.field=&fake_field};
    fake_field=(Field){ .avatar=&avatar, .save=&fake_save, .task=&task,
                        .map_system=&map_system,.location=&map };
    disk_mask=255;badge_mask=65535;permitted=1;
    selected=0;failed=0;withdrawn=0;
    for(unsigned i=0;i<5;i++){
        Route route={.hm=0,.stop=150,.resume=180,.start=0x56,.result=1};
        entries[0]=route;
        Ctx ctx={.table=commands,.pc=script+0x58,.base=script,
                 .manager=&task,.field=&fake_field,.msg=&msg};
        bits=i==1?0:32;msg.file=i==2?210:211;
        script[4]=i==3?0:0x79;
        if(i==4)ctx.pc++;
        calls=0;
        int ret=dispatch(&ctx,fallback);
        if(i)TEST(ret==87 && calls==1);
        else{
            TEST(ret==1 && !calls && ctx.native);
            result=1;
            for(unsigned frame=0;frame<6 && ctx.data[3];frame++)ctx.native(&ctx);
            TEST(!ctx.data[3] && ctx.pc==script+150);
        }
    }
}
