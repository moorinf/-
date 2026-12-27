package cn.spares;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.test.web.servlet.MockMvc;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties = {
    "spring.datasource.url=jdbc:h2:mem:spares_test;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1",
    "spring.datasource.username=sa", "spring.datasource.password="
})
@AutoConfigureMockMvc
class ApiTest {
    @Autowired MockMvc http;
    @Autowired ObjectMapper mapper;
    @Autowired Inventory inventory;

    private void send(UUID id,String type,int n,int version,int status) throws Exception {
        var cmd = new Inventory.Command(id,1,1,type,n,version,"初期验证");
        http.perform(post("/api/movements").contentType("application/json")
            .content(mapper.writeValueAsBytes(cmd))).andExpect(status().is(status));
    }

    @Test void balanceMatchesHistory() throws Exception {
        var first=inventory.read();
        UUID doc = UUID.randomUUID();
        send(doc,"OUT",6,0,200);
        send(doc,"OUT",6,0,200);
        assertEquals(12,inventory.read().balances().getFirst().qty());
        send(doc,"OUT",7,0,409);
        send(UUID.randomUUID(),"OUT",2,1,200);
        send(UUID.randomUUID(),"OUT",11,2,409);
        send(UUID.randomUUID(),"COUNT",9,1,409);
        send(UUID.randomUUID(),"COUNT",9,2,200);
        send(UUID.randomUUID(),"IN",8,3,200);
        var end=inventory.read();
        assertEquals(first.flows().size()+4,end.flows().size());
        assertEquals(17,end.balances().getFirst().qty());
        assertEquals(first.balances().get(1),end.balances().get(1));
        assertEquals(-1,end.flows().get(end.flows().size()-2).delta());
        http.perform(get("/api/state")).andExpect(status().isOk()).andExpect(jsonPath("$.balances[0].qty").value(17));
    }

    @Test void rejectFractionalInput() throws Exception {
        http.perform(post("/api/movements").contentType("application/json")
            .content("{\"quantity\":1.5}")).andExpect(status().isBadRequest());
    }
}
