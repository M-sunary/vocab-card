-- VocabFlow 词汇数据导入脚本

USE vocabflow;

INSERT INTO vocabularies (word, phonetic, meaning, example, scene, week) VALUES
-- 日常问候与寒暄 (Week 1)
('How''s it going?', '/haʊz ɪt ˈɡoʊɪŋ/', '最近怎么样？', 'Hey, how''s it going?', '日常问候与寒暄', 1),
('What''s up?', '/wɑːts ʌp/', '怎么了？/你好', 'What''s up, man?', '日常问候与寒暄', 1),
('Long time no see', '/lɔːŋ taɪm noʊ siː/', '好久不见', 'Long time no see! How have you been?', '日常问候与寒暄', 1),
('Take care', '/teɪk ker/', '保重', 'See you later, take care!', '日常问候与寒暄', 1),
('Catch you later', '/kætʃ ju ˈleɪtər/', '回头见', 'I gotta go. Catch you later!', '日常问候与寒暄', 1),
('Nice to meet you', '/naɪs tə miːt ju/', '很高兴认识你', 'Nice to meet you. I''m Tom.', '日常问候与寒暄', 1),
('Likewise', '/ˈlaɪkwaɪz/', '我也是/同样', 'Nice to meet you. - Likewise!', '日常问候与寒暄', 1),
('absolutely', '/ˌæbsəˈluːtli/', '当然/绝对', 'Are you coming? - Absolutely!', '日常问候与寒暄', 1),

-- 餐厅与点餐 (Week 2)
('table for two', '/ˈteɪbl fɔːr tuː/', '两位', 'Hi, table for two, please.', '餐厅与点餐', 2),
('menu', '/ˈmenjuː/', '菜单', 'Could I see the menu?', '餐厅与点餐', 2),
('order', '/ˈɔːrdər/', '点餐', 'Are you ready to order?', '餐厅与点餐', 2),
('recommend', '/ˌrekəˈmend/', '推荐', 'What do you recommend?', '餐厅与点餐', 2),
('appetizer', '/ˈæpɪtaɪzər/', '开胃菜', 'I''ll start with an appetizer.', '餐厅与点餐', 2),
('main course', '/meɪn kɔːrs/', '主菜', 'For the main course, I''ll have steak.', '餐厅与点餐', 2),
('bill', '/bɪl/', '账单', 'Could I have the bill, please?', '餐厅与点餐', 2),
('tip', '/tɪp/', '小费', 'The tip is included.', '餐厅与点餐', 2),
('to go', '/tə ɡoʊ/', '打包/外带', 'I''d like this to go.', '餐厅与点餐', 2),
('dine in', '/daɪn ɪn/', '堂食', 'For here or to go? - Dine in.', '餐厅与点餐', 2),

-- 购物场景 (Week 3)
('browse', '/braʊz/', '随便看看', 'I''m just browsing, thanks.', '购物场景', 3),
('try on', '/traɪ ɑːn/', '试穿', 'Can I try this on?', '购物场景', 3),
('fitting room', '/ˈfɪtɪŋ ruːm/', '试衣间', 'Where''s the fitting room?', '购物场景', 3),
('size', '/saɪz/', '尺码', 'Do you have this in a larger size?', '购物场景', 3),
('discount', '/ˈdɪskaʊnt/', '折扣', 'Is there any discount?', '购物场景', 3),
('on sale', '/ɑːn seɪl/', '打折中', 'These shoes are on sale.', '购物场景', 3),
('receipt', '/rɪˈsiːt/', '收据', 'Could I have a receipt?', '购物场景', 3),
('refund', '/ˈriːfʌnd/', '退款', 'I''d like a refund, please.', '购物场景', 3),
('exchange', '/ɪksˈtʃeɪndʒ/', '换货', 'Can I exchange this?', '购物场景', 3),
('cash or card', '/kæʃ ɔːr kɑːrd/', '现金还是刷卡', 'Cash or card? - Card, please.', '购物场景', 3),

-- 职场基础 (Week 4)
('meeting', '/ˈmiːtɪŋ/', '会议', 'We have a meeting at 10.', '职场基础', 4),
('deadline', '/ˈdedlaɪn/', '截止日期', 'When is the deadline?', '职场基础', 4),
('schedule', '/ˈskedʒuːl/', '日程安排', 'Let me check my schedule.', '职场基础', 4),
('follow up', '/ˈfɑːloʊ ʌp/', '跟进', 'I''ll follow up on this.', '职场基础', 4),
('get back to', '/ɡet bæk tə/', '稍后回复', 'Let me get back to you on that.', '职场基础', 4),
('ASAP', '/ˌeɪ es eɪ ˈpiː/', '尽快', 'I need this ASAP.', '职场基础', 4),
('FYI', '/ˌef waɪ ˈaɪ/', '供参考', 'FYI, the meeting is postponed.', '职场基础', 4),
('touch base', '/tʌtʃ beɪs/', '简短沟通', 'Let''s touch base tomorrow.', '职场基础', 4),
('on the same page', '/ɑːn ðə seɪm peɪdʒ/', '达成共识', 'Are we on the same page?', '职场基础', 4),
('wrap up', '/ræp ʌp/', '结束/总结', 'Let''s wrap up the meeting.', '职场基础', 4),

-- 旅行与交通 (Week 5)
('one-way', '/wʌn weɪ/', '单程', 'A one-way ticket to London, please.', '旅行与交通', 5),
('round-trip', '/raʊnd trɪp/', '往返', 'I need a round-trip ticket.', '旅行与交通', 5),
('boarding pass', '/ˈbɔːrdɪŋ pæs/', '登机牌', 'Here''s my boarding pass.', '旅行与交通', 5),
('gate', '/ɡeɪt/', '登机口', 'Which gate is my flight?', '旅行与交通', 5),
('delay', '/dɪˈleɪ/', '延误', 'The flight is delayed by 2 hours.', '旅行与交通', 5),
('layover', '/ˈleɪoʊvər/', '转机停留', 'I have a 3-hour layover in Dubai.', '旅行与交通', 5),
('baggage claim', '/ˈbæɡɪdʒ kleɪm/', '行李提取', 'Where is baggage claim?', '旅行与交通', 5),
('customs', '/ˈkʌstəmz/', '海关', 'Go through customs first.', '旅行与交通', 5),
('declare', '/dɪˈkler/', '申报', 'Anything to declare? - Nothing.', '旅行与交通', 5),
('jet lag', '/dʒet læɡ/', '时差反应', 'I''m suffering from jet lag.', '旅行与交通', 5),

-- 酒店住宿 (Week 6)
('reservation', '/ˌrezərˈveɪʃn/', '预订', 'I have a reservation under Smith.', '酒店住宿', 6),
('check in', '/tʃek ɪn/', '入住', 'I''d like to check in, please.', '酒店住宿', 6),
('check out', '/tʃek aʊt/', '退房', 'What time is check-out?', '酒店住宿', 6),
('vacancy', '/ˈveɪkənsi/', '空房', 'Do you have any vacancies?', '酒店住宿', 6),
('double room', '/ˈdʌbl ruːm/', '双人间', 'A double room for two nights.', '酒店住宿', 6),
('complimentary', '/ˌkɑːmplɪˈmentəri/', '免费赠送的', 'Breakfast is complimentary.', '酒店住宿', 6),
('amenities', '/əˈmenətiz/', '设施/便利设施', 'What amenities do you have?', '酒店住宿', 6),
('room service', '/ruːm ˈsɜːrvɪs/', '客房服务', 'I''d like to order room service.', '酒店住宿', 6),
('housekeeping', '/ˈhaʊskiːpɪŋ/', '客房清洁', 'Could you send housekeeping?', '酒店住宿', 6),
('wake-up call', '/weɪk ʌp kɔːl/', '叫醒服务', 'I need a wake-up call at 7 AM.', '酒店住宿', 6),

-- 看病就医 (Week 7)
('appointment', '/əˈpɔɪntmənt/', '预约', 'I''d like to make an appointment.', '看病就医', 7),
('symptom', '/ˈsɪmptəm/', '症状', 'What are your symptoms?', '看病就医', 7),
('fever', '/ˈfiːvər/', '发烧', 'I have a fever.', '看病就医', 7),
('sore throat', '/sɔːr θroʊt/', '喉咙痛', 'I have a sore throat.', '看病就医', 7),
('headache', '/ˈhedeɪk/', '头痛', 'I''ve had a headache all day.', '看病就医', 7),
('prescription', '/prɪˈskrɪpʃn/', '处方', 'Here''s your prescription.', '看病就医', 7),
('pharmacy', '/ˈfɑːrməsi/', '药房', 'Where''s the nearest pharmacy?', '看病就医', 7),
('allergic', '/əˈlɜːrdʒɪk/', '过敏的', 'I''m allergic to penicillin.', '看病就医', 7),
('insurance', '/ɪnˈʃʊrəns/', '保险', 'Do you accept insurance?', '看病就医', 7),
('side effect', '/saɪd ɪˈfekt/', '副作用', 'Are there any side effects?', '看病就医', 7),

-- 求职面试 (Week 8)
('resume', '/ˈrezəmeɪ/', '简历', 'Please submit your resume.', '求职面试', 8),
('apply for', '/əˈplaɪ fɔːr/', '申请', 'I''d like to apply for this position.', '求职面试', 8),
('interview', '/ˈɪntərvjuː/', '面试', 'When is the interview?', '求职面试', 8),
('strength', '/streŋθ/', '优势', 'What are your strengths?', '求职面试', 8),
('weakness', '/ˈwiːknəs/', '弱点', 'What''s your biggest weakness?', '求职面试', 8),
('experience', '/ɪkˈspɪriəns/', '经验', 'I have 5 years of experience.', '求职面试', 8),
('qualified', '/ˈkwɑːlɪfaɪd/', '有资格的', 'I''m qualified for this role.', '求职面试', 8),
('salary', '/ˈsæləri/', '薪资', 'What''s the salary range?', '求职面试', 8),
('benefit', '/ˈbenɪfɪt/', '福利', 'What benefits do you offer?', '求职面试', 8),
('hire', '/ˈhaɪər/', '雇用', 'We''d like to hire you.', '求职面试', 8),

-- 电话沟通 (Week 9)
('Speaking', '/ˈspiːkɪŋ/', '我就是（电话用语）', 'May I speak to John? - Speaking.', '电话沟通', 9),
('hold on', '/hoʊld ɑːn/', '稍等', 'Hold on, please.', '电话沟通', 9),
('put through', '/pʊt θruː/', '转接', 'I''ll put you through.', '电话沟通', 9),
('leave a message', '/liːv ə ˈmesɪdʒ/', '留言', 'Would you like to leave a message?', '电话沟通', 9),
('call back', '/kɔːl bæk/', '回电', 'Can I call you back?', '电话沟通', 9),
('hang up', '/hæŋ ʌp/', '挂断', 'Don''t hang up!', '电话沟通', 9),
('wrong number', '/rɔːŋ ˈnʌmbər/', '打错电话了', 'You''ve got the wrong number.', '电话沟通', 9),
('break up', '/breɪk ʌp/', '信号断断续续', 'You''re breaking up.', '电话沟通', 9),
('speak up', '/spiːk ʌp/', '大声点', 'Could you speak up?', '电话沟通', 9),
('get cut off', '/ɡet kʌt ɔːf/', '断线', 'Sorry, we got cut off.', '电话沟通', 9),

-- 社交与邀约 (Week 10)
('hang out', '/hæŋ aʊt/', '出去玩', 'Wanna hang out this weekend?', '社交与邀约', 10),
('grab a drink', '/ɡræb ə drɪŋk/', '喝一杯', 'Let''s grab a drink after work.', '社交与邀约', 10),
('It''s my treat', '/ɪts maɪ triːt/', '我请客', 'Let me pay. It''s my treat!', '社交与邀约', 10),
('split the bill', '/splɪt ðə bɪl/', 'AA制', 'Let''s split the bill.', '社交与邀约', 10),
('rain check', '/reɪn tʃek/', '改天再约', 'Can I take a rain check?', '社交与邀约', 10),
('count me in', '/kaʊnt mi ɪn/', '算我一个', 'Count me in!', '社交与邀约', 10),
('I''ll pass', '/aɪl pæs/', '我就不参加了', 'Want to go karaoke? - I''ll pass this time.', '社交与邀约', 10),
('RSVP', '/ˌɑːr es viː ˈpiː/', '请回复', 'Please RSVP by Friday.', '社交与邀约', 10),
('show up', '/ʃoʊ ʌp/', '出现/到场', 'Thanks for showing up!', '社交与邀约', 10),
('no-show', '/noʊ ʃoʊ/', '放鸽子', 'He was a no-show again.', '社交与邀约', 10),

-- 紧急情况 (Week 11)
('emergency', '/ɪˈmɜːrdʒənsi/', '紧急情况', 'This is an emergency!', '紧急情况', 11),
('Help!', '/help/', '救命！', 'Help! Call 911!', '紧急情况', 11),
('ambulance', '/ˈæmbjələns/', '救护车', 'Call an ambulance!', '紧急情况', 11),
('fire department', '/faɪər dɪˈpɑːrtmənt/', '消防队', 'Contact the fire department.', '紧急情况', 11),
('police', '/pəˈliːs/', '警察', 'I need to call the police.', '紧急情况', 11),
('injured', '/ˈɪndʒərd/', '受伤的', 'Someone is injured.', '紧急情况', 11),
('unconscious', '/ʌnˈkɑːnʃəs/', '失去意识', 'He''s unconscious.', '紧急情况', 11),
('stolen', '/ˈstoʊlən/', '被偷的', 'My wallet was stolen.', '紧急情况', 11),
('lost', '/lɔːst/', '丢失/迷路', 'I''m lost. Can you help me?', '紧急情况', 11),
('embassy', '/ˈembəsi/', '大使馆', 'Where is the Chinese embassy?', '紧急情况', 11),

-- 表达观点与情绪 (Week 12)
('I think', '/aɪ θɪŋk/', '我认为', 'I think you''re right.', '表达观点与情绪', 12),
('In my opinion', '/ɪn maɪ əˈpɪnjən/', '在我看来', 'In my opinion, it''s too expensive.', '表达观点与情绪', 12),
('I agree', '/aɪ əˈɡriː/', '我同意', 'I totally agree with you.', '表达观点与情绪', 12),
('I disagree', '/aɪ ˌdɪsəˈɡriː/', '我不同意', 'I disagree. Here''s why...', '表达观点与情绪', 12),
('That makes sense', '/ðæt meɪks sens/', '有道理', 'That makes sense to me.', '表达观点与情绪', 12),
('I''m not sure', '/aɪm nɑːt ʃʊr/', '我不确定', 'I''m not sure about that.', '表达观点与情绪', 12),
('frustrated', '/ˈfrʌstreɪtɪd/', '沮丧的', 'I''m so frustrated right now.', '表达观点与情绪', 12),
('excited', '/ɪkˈsaɪtɪd/', '兴奋的', 'I''m excited about the trip!', '表达观点与情绪', 12),
('disappointed', '/ˌdɪsəˈpɔɪntɪd/', '失望的', 'I''m a bit disappointed.', '表达观点与情绪', 12),
('relieved', '/rɪˈliːvd/', '松了口气', 'I''m so relieved it''s over.', '表达观点与情绪', 12);

-- 验证导入结果
SELECT scene, week, COUNT(*) as count FROM vocabularies GROUP BY scene, week ORDER BY week;
SELECT COUNT(*) as total FROM vocabularies;
