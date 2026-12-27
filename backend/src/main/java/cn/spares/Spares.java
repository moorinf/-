package cn.spares;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.core.io.ClassPathResource;

@SpringBootApplication
public class Spares {
    public static void main(String[] args) {
        SpringApplication.run(Spares.class, args);
    }

    @Bean
    ApplicationRunner initDemo(Inventory inventory, ObjectMapper mapper) {
        return args -> {
            try (var in = new ClassPathResource("sample.json").getInputStream()) {
                inventory.seed(mapper.readValue(in, Inventory.State.class));
            }
        };
    }
}
